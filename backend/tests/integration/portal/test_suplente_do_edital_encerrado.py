"""O suplente do Edital encerrado lê que ele encerrou e até quando pode ser chamado (225, FR-12753).

As frases estão em `tests/unit/portal/test_situacao_no_desfecho_do_edital.py`; aqui, a tela: a
validade só chega à situação se a view a ler, com os registros da `187`.
"""

import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.divulgacao.application import validade
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.application.finalizacao import close_process
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.domain import Actor
from tests.fixtures.divulgacao import entrar_como_titular
from tests.fixtures.encerramento import encerrar_antes_da_113
from tests.integration.divulgacao.test_validade_em_execucao import (
    DOIS_ANOS_UMA_VEZ,
    _adiantado,
    _definitiva,
    _montar,
    _proxima,
    _registrar,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def suplente_de_edital_encerrado(
    gestor, api_client, manager_headers, process_payload, *, regra=DOIS_ANOS_UMA_VEZ
):
    """`(edital, inscrição)`: quem está na fila, com a definitiva publicada e o Edital encerrado."""
    edital, _ = _montar(
        gestor, api_client, manager_headers, process_payload, regra=regra, prefixo="suplente-225"
    )
    publicacao = _definitiva(edital)
    if regra is not None:
        _registrar(edital, gestor, publicacao)
    inscricao = Inscricao.objects.get(pk=_proxima(edital))
    edital = Edital.objects.get(pk=edital.pk)
    encerrar_antes_da_113(
        actor=Actor("gestora.validade", "cefor", frozenset({"edital:encerrar"})),
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason="Fim da seleção.",
        idempotency_key="encerrar-suplente-225",
        correlation_id="225",
    )
    return edital, inscricao


def sua_situacao(client, inscricao):
    entrar_como_titular(client, inscricao)
    corpo = client.get(reverse("portal:acompanhamento", args=[inscricao.id])).content.decode()
    inicio = corpo.index('<section class="situacao-da-inscricao"')
    trecho = corpo[inicio : corpo.index("</section>", inicio)]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", trecho)).strip()


def test_com_validade_a_tela_diz_ate_quando_e_depois_que_terminou(
    client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    edital, inscricao = suplente_de_edital_encerrado(
        gestor, api_client, manager_headers, process_payload
    )
    termino = validade.situacao_da_validade(edital).situacao.termino

    texto = sua_situacao(client, inscricao)
    assert "Aguardando chamada" in texto
    assert f"O Edital foi encerrado em {timezone.localdate():%d/%m/%Y}." in texto
    assert f"Você ainda pode ser chamado até {termino:%d/%m/%Y}" in texto

    with _adiantado((termino - timezone.localdate()).days + 2):
        # A sessão de hoje não sobrevive ao relógio adiantado: entra-se de novo.
        client.cookies.clear()
        texto = sua_situacao(client, inscricao)
    assert f"terminou em {termino:%d/%m/%Y}, e não há mais novas chamadas" in texto
    assert "Novas chamadas, se houver" not in texto


@pytest.mark.parametrize("regra", [DOIS_ANOS_UMA_VEZ, None], ids=["vigente", "sem-validade"])
def test_com_o_processo_encerrado_nao_ha_mais_chamada(
    regra, client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """O GPS recusa toda convocação de Processo em estado final; nenhuma tela pode prometê-la."""
    edital, inscricao = suplente_de_edital_encerrado(
        gestor, api_client, manager_headers, process_payload, regra=regra
    )
    processo = edital.processo
    processo.refresh_from_db()
    close_process(
        actor=Actor("gestora.validade", "cefor", frozenset({"processo:encerrar"})),
        processo_id=processo.id,
        expected_revision=processo.revision,
        reason="Fim do Processo.",
        idempotency_key="encerrar-processo-225",
        correlation_id="225",
    )

    texto = sua_situacao(client, inscricao)
    assert "Aguardando chamada" in texto
    assert "O Edital foi encerrado em" in texto
    assert "Este processo seletivo terminou, e não há mais novas chamadas." in texto
    assert "ainda pode ser chamado" not in texto
    assert "se houver" not in texto

    # A página da convocação, de quem não foi chamado, dizia a mesma promessa.
    pagina = client.get(reverse("portal:convocacao", args=[inscricao.id])).content.decode()
    assert "Este processo seletivo terminou, e não há mais novas chamadas." in pagina
    assert "quando ela acontecer" not in pagina


def test_sem_validade_a_tela_diz_so_que_encerrou(
    client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    _, inscricao = suplente_de_edital_encerrado(
        gestor, api_client, manager_headers, process_payload, regra=None
    )
    texto = sua_situacao(client, inscricao)
    assert "Aguardando chamada" in texto
    assert "O Edital foi encerrado em" in texto
    assert "ainda pode ser chamado" not in texto
