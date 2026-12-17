"""O ato de retomada (194, US2, FR-9610 a FR-9616)."""

import pytest

from processo_seletivo.inscricoes.application import suspensao_atos as atos
from processo_seletivo.inscricoes.models import RetomadaDasInscricoes, SuspensaoDasInscricoes
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.suspensao import AUTORIDADE, gestor, retomar, suspender

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def test_a_retomada_fecha_a_suspensao_e_devolve_o_periodo_publicado(selecao):
    suspender(selecao)

    declarado = retomar(selecao)

    retomada = RetomadaDasInscricoes.objects.get(pk=declarado["id"])
    assert retomada.suspensao.numero == declarado["numero"] == 1
    assert retomada.termino_que_vale == retomada.suspensao.termino_publicado
    assert retomada.retificacao_citada is None
    assert atos.suspensao_aberta(selecao.id) is None


def test_sem_suspensao_nao_ha_o_que_retomar(selecao):
    with pytest.raises(DomainError) as recusa:
        atos.previa_da_retomada(
            actor=gestor(),
            edital_id=selecao.id,
            motivo="Sem motivo real.",
            autoridade_id=AUTORIDADE,
        )

    assert recusa.value.code == "nao_ha_suspensao"


def test_suspender_de_novo_cria_a_numero_dois(selecao):
    """FR-9616: cada par fica no histórico."""
    suspender(selecao)
    retomar(selecao)

    declarado = suspender(selecao)

    assert declarado["numero"] == 2
    assert [s.numero for s in atos.historico(selecao)] == [2, 1]
    assert SuspensaoDasInscricoes.objects.filter(retomada__isnull=True).count() == 1


def test_os_documentos_publicos_sao_lidos_por_um_leitor_so(selecao):
    """FR-9640, FR-9685: suspensão e retomada, mais recente primeiro."""
    suspender(selecao)
    retomar(selecao)

    titulos = [item.titulo for item in atos.documentos_publicos(selecao)]

    assert titulos == ["Retomada das inscrições nº 1", "Suspensão das inscrições nº 1"]
    conteudo, titulo = atos.documento_publico(selecao, "retomada", 1)
    assert conteudo.startswith(b"%PDF") and titulo == "Retomada das inscrições nº 1"
    assert atos.documento_publico(selecao, "suspensao", 9) is None
