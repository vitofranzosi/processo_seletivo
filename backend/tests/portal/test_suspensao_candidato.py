"""A candidata durante a suspensão das inscrições (194, US3, FR-9630 a FR-9634, FR-9655).

O rascunho guardado e em leitura, com a frase da suspensão; a inscrição enviada, com o caminho para
desistir; a lista e o Requerimento sem "terminaram". E o cancelamento da titular aceito durante a
suspensão — as recusas da `190` continuam as de antes.
"""

import pytest
from django.urls import reverse

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.application.finalizacao import cancel_edital
from tests.conftest import ator_institucional
from tests.fixtures.cancelamento import cancelar, enviar
from tests.fixtures.candidato import MARIA, identificar
from tests.fixtures.suspensao import retomar, suspender

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def sessao(client, inscricao_de_maria):
    identificar(client, MARIA)
    return client


def _corpo(client, nome, inscricao):
    return client.get(reverse(f"portal:{nome}", args=[inscricao.pk])).content.decode()


def test_o_rascunho_diz_suspensas_e_guardado(sessao, inscricao_de_maria, selecao):
    suspender(selecao)
    corpo = _corpo(sessao, "inscricao", inscricao_de_maria)

    assert "As inscrições estão suspensas desde" in corpo
    assert "Seu rascunho fica guardado" in corpo
    assert "não pode mais ser" not in corpo


def test_retomadas_o_rascunho_volta_sem_aviso(sessao, inscricao_de_maria, selecao):
    suspender(selecao)
    retomar(selecao)

    assert "suspensas" not in _corpo(sessao, "inscricao", inscricao_de_maria)


def test_com_o_edital_cancelado_o_rascunho_diz_cancelado(sessao, inscricao_de_maria, selecao):
    """FR-9632: o Edital cancelado não "terminou"."""
    cancel_edital(
        actor=ator_institucional("gustavo.gestor", "edital:cancelar"),
        edital_id=selecao.id,
        expected_revision=selecao.revision,
        reason="A oferta não será viável.",
        idempotency_key="cancelar-194-rascunho",
        correlation_id="194",
    )
    corpo = _corpo(sessao, "inscricao", inscricao_de_maria)

    assert "O Edital foi cancelado em" in corpo
    assert "não pode mais ser" not in corpo


def test_a_lista_diz_suspensas_para_o_rascunho(sessao, inscricao_de_maria, selecao):
    suspender(selecao)
    corpo = sessao.get(reverse("portal:inscricoes")).content.decode()

    assert "Inscrições suspensas desde" in corpo


def test_a_inscricao_enviada_diz_suspensas_e_oferece_cancelar(sessao, inscricao_de_maria, selecao):
    """FR-9634, FR-9655: continua enviada, e a titular pode desistir."""
    enviada = enviar(inscricao_de_maria)
    suspender(selecao)

    conferencia = _corpo(sessao, "inscricao", enviada)
    acompanhamento = _corpo(sessao, "acompanhamento", enviada)

    assert "As inscrições estão suspensas desde" in conferencia
    assert "Cancelar esta inscrição" in conferencia
    assert "As inscrições estão suspensas desde" in acompanhamento
    assert Inscricao.objects.get(pk=enviada.pk).status == Inscricao.Status.SUBMETIDA


def test_o_cancelamento_da_titular_passa_durante_a_suspensao(inscricao_de_maria, selecao):
    enviada = enviar(inscricao_de_maria)
    suspender(selecao)

    resultado = cancelar(enviada)

    assert resultado.cancelada
    assert Inscricao.objects.get(pk=enviada.pk).status == Inscricao.Status.CANCELADA


def test_o_requerimento_diz_o_motivo_do_fechamento():
    """FR-9632: suspensas e Edital cancelado têm frase própria; o resto, a de sempre."""
    from datetime import datetime

    from processo_seletivo.inscricoes.application import suspensao
    from processo_seletivo.requerimentos.application.selectors import (
        INSCRICOES_ENCERRADAS,
        _frase_do_fechamento,
    )
    from processo_seletivo.shared.tempo import ZONA

    quando = datetime(2027, 1, 8, 12, tzinfo=ZONA)

    titulo, explicacao = _frase_do_fechamento((suspensao.SUSPENSAS, quando))
    assert titulo == "As inscrições estão suspensas"
    assert "desde 08/01/2027" in explicacao
    assert "terminaram" not in titulo
    titulo, _ = _frase_do_fechamento((suspensao.EDITAL_CANCELADO, quando))
    assert titulo == "O Edital foi cancelado"
    assert _frase_do_fechamento((suspensao.ENCERRADAS, quando)) == INSCRICOES_ENCERRADAS
