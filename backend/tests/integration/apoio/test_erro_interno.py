"""A página do erro interno mostra um código que leva à linha do log (235, US3)."""

import json
import logging
import re
import uuid

import pytest
from django.db import connection
from django.urls import reverse

from processo_seletivo.apoio.domain import nomes
from processo_seletivo.portal import views
from processo_seletivo.shared import requisicao
from processo_seletivo.shared.observability import JsonFormatter
from tests.fixtures.candidato import MARIA

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def do_django():
    """As linhas do `django.request`, no formato do journal."""
    linhas = []

    class Coletor(logging.Handler):
        def emit(self, registro):
            linhas.append(json.loads(self.format(registro)))

    coletor = Coletor()
    coletor.setFormatter(JsonFormatter())
    registrador = logging.getLogger("django.request")
    registrador.addHandler(coletor)
    yield linhas
    registrador.removeHandler(coletor)


def _quebrar(monkeypatch, nome):
    def quebrado(*_args, **_kwargs):
        raise RuntimeError("a causa técnica")

    monkeypatch.setattr(views, nome, quebrado)


def _codigo(resposta):
    return re.search(r'class="referencia">([^<]+)<', resposta.content.decode()).group(1)


def test_a_falha_no_envio_mostra_o_codigo_e_registra_o_ato(
    client, pronta, tentativas, do_django, monkeypatch
):
    _quebrar(monkeypatch, "enviar_inscricao")
    client.raise_request_exception = False

    resposta = client.post(
        reverse("portal:revisao", args=[pronta.id]), {"veracidade": "on", "ciencia": "on"}
    )

    assert resposta.status_code == 500
    codigo = _codigo(resposta)
    assert re.fullmatch(r"[2-9A-HJKMNP-Z]{4}-[2-9A-HJKMNP-Z]{4}", codigo)
    pagina = resposta.content.decode()
    assert "não espere: tente de novo agora" in pagina and "alguns minutos" not in pagina
    assert "a causa técnica" not in pagina
    # O código leva à linha do erro, e a linha leva à requisição (SC-7102).
    (linha,) = [linha for linha in do_django if linha.get("reference") == codigo]
    assert linha["correlationId"] == resposta["X-Correlation-ID"]
    assert "a causa técnica" in linha["exception"]
    # E o registro diz de quem era e o que fazia (FR-13723).
    (registro,) = tentativas()
    assert (registro.ato, registro.natureza) == (nomes.ENVIAR_INSCRICAO, nomes.FALHA)
    assert (registro.referencia, registro.pessoa) == (codigo, MARIA.subject)
    assert registro.inscricao_id == pronta.id


def test_uma_pagina_qualquer_que_falha_diz_qual_era(client, maria, tentativas, monkeypatch):
    _quebrar(monkeypatch, "_convocacoes_da_lista")
    client.raise_request_exception = False
    resposta = client.get(reverse("portal:inscricoes"))
    (registro,) = tentativas()
    assert (registro.ato, registro.referencia) == (nomes.PAGINA, _codigo(resposta))
    assert registro.detalhe == {"pagina": "portal:inscricoes"}
    assert registro.pessoa == MARIA.subject


def test_sem_conexao_em_uso_a_pagina_sai_e_nao_se_abre_outra(
    client, selecao, tentativas, do_django, monkeypatch
):
    """Banco fora do ar não atrasa a página de erro (decisão 005)."""
    _quebrar(monkeypatch, "vitrine")
    from processo_seletivo.portal import urls

    rota = next(item for item in urls.urlpatterns if item.name == "vitrine")
    monkeypatch.setattr(rota, "callback", views.vitrine)
    client.raise_request_exception = False
    connection.close()

    resposta = client.get(reverse("portal:vitrine"))

    assert connection.connection is None, "a página abriu uma conexão"
    codigo = _codigo(resposta)
    assert any(linha.get("reference") == codigo for linha in do_django)
    assert tentativas() == []


def test_na_gestao_o_registro_nao_diz_pessoa(client, seletor_ligado, tentativas, monkeypatch):
    from processo_seletivo.interface import urls

    def quebrado(*_args, **_kwargs):
        from processo_seletivo.unidades.models import Unidade

        list(Unidade.objects.all())
        raise RuntimeError

    rota = next(item for item in urls.urlpatterns if item.name == "identificar")
    monkeypatch.setattr(rota, "callback", quebrado)
    client.raise_request_exception = False
    resposta = client.get(reverse("interface:identificar"))
    assert _codigo(resposta)
    (registro,) = tentativas()
    assert (registro.ato, registro.pessoa) == (nomes.PAGINA, "")


def test_toda_linha_da_requisicao_leva_a_correlacao(client, logs):  # noqa: F811
    identificador = str(uuid.uuid4())
    for _ in range(2):
        client.post(
            reverse("portal:acesso"),
            {"email": "x@exemplo.test"},
            headers={"X-Correlation-ID": identificador},
        )
    linhas = [json.loads(linha) for linha in logs]
    assert linhas and all(linha["correlationId"] == identificador for linha in linhas)
    assert requisicao.correlacao() == "", "a correlação não vaza para fora da requisição"


def test_o_codigo_se_acha_como_a_pessoa_o_copiou():
    codigo = requisicao.referencia("qualquer")
    assert codigo == requisicao.referencia("qualquer") != requisicao.referencia("outra")
    assert requisicao.normalizar_referencia(f" {codigo.lower().replace('-', ' ')} ") == codigo
    assert requisicao.normalizar_referencia("INS-2026-AAAA2222") == ""
    assert requisicao.normalizar_referencia("0000-0000") == ""
