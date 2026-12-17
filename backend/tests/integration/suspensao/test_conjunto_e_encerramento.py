"""Suspensas, a comissão não fecha o conjunto; encerrar recusa, cancelar passa (194, US6)."""

import pytest
from django.utils import timezone

from processo_seletivo.avaliacoes.application.distribuicao import _exigir_conjunto_fechado
from processo_seletivo.inscricoes.application import suspensao_atos as atos
from processo_seletivo.processos.application import pendencias_do_edital as pendencias
from processo_seletivo.processos.application.finalizacao import cancel_edital
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.suspensao import AUTORIDADE, gestor, suspender

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def test_distribuir_recusa_com_a_frase_da_suspensao(selecao):
    """FR-9659, FR-9660."""
    suspender(selecao)

    with pytest.raises(DomainError) as recusa:
        _exigir_conjunto_fechado(selecao)

    assert recusa.value.code == "inscricoes_suspensas"
    assert "suspensas desde" in recusa.value.detail
    assert "cancele o Edital" in recusa.value.detail


def test_encerrar_recusa_com_as_inscricoes_suspensas(selecao):
    """FR-9661: suspenso é como aberto para o encerramento."""
    suspender(selecao)

    tipos = [s.tipo for s in pendencias.impedimentos(selecao, agora=timezone.now())]

    assert pendencias.PERIODO_SUSPENSO in tipos
    frase = pendencias.frase(
        next(s for s in pendencias.impedimentos(selecao, agora=timezone.now()))
    )
    assert "suspensas desde" in frase


def test_cancelar_passa_e_depois_nao_ha_retomada(selecao):
    """FR-9661, FR-9676."""
    suspender(selecao)

    cancel_edital(
        actor=ator_institucional("gustavo.gestor", "edital:cancelar"),
        edital_id=selecao.id,
        expected_revision=selecao.revision,
        reason="A oferta não será viável.",
        idempotency_key="cancelar-suspenso",
        correlation_id="194",
    )

    with pytest.raises(DomainError) as recusa:
        atos.previa_da_retomada(
            actor=gestor(),
            edital_id=selecao.id,
            motivo="Tentativa de retomar.",
            autoridade_id=AUTORIDADE,
        )
    assert recusa.value.code == "edital_nao_publicado"
    assert "cancelado" in recusa.value.detail
