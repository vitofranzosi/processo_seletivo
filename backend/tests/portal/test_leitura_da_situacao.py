"""A leitura do "Acompanhar" com a memória da página diz o mesmo que sem ela (247, FR-14904).

O portal passou a ler cada fato uma vez só. O que a pessoa vê não pode mudar por isso, e a abertura
seguinte tem de ver o que mudou no meio.
"""

import re
from contextlib import nullcontext

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.portal import views
from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from tests.fixtures.candidato import identificar
from tests.fixtures.divulgacao import emitir, montar_marco, pontuar, publicar_o_ato
from tests.fixtures.edital import cabe_recurso

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def com_recurso_aberto(client, gestor, api_client, manager_headers, process_payload):
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=92,
        codigo="0792",
        janela_recursal=cabe_recurso(),
    )
    primeira, _ = pontuar(cenario, gestor, ["90.0000", "70.0000"], primeiro=921, sufixo="92")
    cenario["ato"] = emitir(cenario, gestor, chave="emitir-247b")
    identificar(
        client,
        IdentidadeDoCandidato(
            primeira.identity_subject, primeira.nome, primeira.cpf, "quem@exemplo.test"
        ),
    )
    cenario["abrir"] = lambda: client.get(
        reverse("portal:acompanhamento", args=[primeira.pk])
    ).content.decode()
    cenario["primeira"] = primeira
    return cenario


def sem_token(pagina):
    return re.sub(r'(csrfmiddlewaretoken" value=")[^"]*', r"\1", pagina)


def test_a_mesma_pagina_com_menos_consultas(com_recurso_aberto, monkeypatch):
    publicar_o_ato(com_recurso_aberto, chave="publicar-247b")
    abrir = com_recurso_aberto["abrir"]
    with CaptureQueriesContext(connection) as com_memoria:
        lida = sem_token(abrir())
    monkeypatch.setattr(views, "leitura_unica", nullcontext)
    with CaptureQueriesContext(connection) as sem_memoria:
        relida = sem_token(abrir())

    assert "pode recorrer até" in lida
    assert lida == relida
    assert len(com_memoria) < len(sem_memoria)


def test_a_abertura_seguinte_ve_o_que_mudou(com_recurso_aberto):
    antes = com_recurso_aberto["abrir"]()
    publicar_o_ato(com_recurso_aberto, chave="publicar-247b")
    depois = com_recurso_aberto["abrir"]()

    assert "Inscrição enviada" in antes and "Aguardando resultado definitivo" not in antes
    assert "Aguardando resultado definitivo" in depois


def test_a_leitura_nao_registra_que_a_pessoa_abriu(com_recurso_aberto):
    """O Apoio chama esta função, e quem abriu ali não é a pessoa (FR-14901)."""
    from processo_seletivo.auditoria.models import RegistroAuditoria
    from processo_seletivo.publicacoes.application.selectors import versoes_vigentes

    inscricao = com_recurso_aberto["primeira"]
    versao = versoes_vigentes(edital_ids=[inscricao.edital_id])[inscricao.edital_id]
    antes = RegistroAuditoria.objects.count()
    with CaptureQueriesContext(connection) as lidas:
        views.ler_a_situacao(inscricao, versao, agora=timezone.now())

    assert RegistroAuditoria.objects.count() == antes
    assert not [q for q in lidas if re.match(r"\s*(INSERT|UPDATE|DELETE)", q["sql"], re.I)]
