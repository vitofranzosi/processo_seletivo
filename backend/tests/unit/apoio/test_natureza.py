"""De quem é a vez, em toda situação que o portal conhece (247, FR-14910 a FR-14915)."""

import pytest

from processo_seletivo.apoio.domain import natureza as n
from processo_seletivo.portal import situacao


def lida(codigo, *, provisoria=True, vez=False):
    return situacao.Situacao(codigo, codigo, provisoria, vez_da_pessoa=vez)


def test_toda_situacao_do_portal_tem_natureza():
    """A que faltar sai sem etiqueta na tela, e reprova aqui (FR-14915, EC-4)."""
    assert set(n.DA_SITUACAO) == set(situacao.TOM)
    assert n.da_situacao(lida("SITUACAO_NOVA")) is None


@pytest.mark.parametrize(
    ("vez", "processo_final", "esperada"),
    [(True, False, n.ACAO), (False, False, n.ANALISE), (True, True, n.ENCERRADA)],
)
def test_a_convocacao_depende_de_quem_age(vez, processo_final, esperada):
    convocada = lida("CONVOCADO", vez=vez)
    assert n.da_situacao(convocada, processo_final=processo_final) is esperada


def test_o_recurso_apresentado_espera_a_comissao_e_o_opcional_nao_muda_nada():
    assert n.da_situacao(lida("AGUARDANDO_DEFINITIVO")) is n.AGUARDA
    assert n.da_situacao(lida("AGUARDANDO_DEFINITIVO"), recurso_em_analise=True) is n.ANALISE
    assert n.da_situacao(lida("ELIMINADO", provisoria=False), recurso_em_analise=True) is n.ANALISE


def test_a_identificacao_pedida_e_acao():
    assert n.da_situacao(lida("INSCRICAO_ENVIADA"), identificar=True) is n.ACAO


def test_no_edital_que_terminou_so_espera_quem_ainda_pode_ser_chamado():
    chamavel, parado = lida("AGUARDANDO_CHAMADA"), lida("AGUARDANDO_CHAMADA", provisoria=False)
    assert n.da_situacao(chamavel, terminou=True) is n.AGUARDA
    assert n.da_situacao(parado, terminou=True) is n.ENCERRADA


def test_a_ordem_da_lista_e_a_de_quem_precisa_agir():
    ordenadas = sorted({*n.DA_SITUACAO.values()}, key=lambda x: x.ordem)
    assert ordenadas == [n.ACAO, n.ANALISE, n.AGUARDA, n.SEM_PENDENCIA, n.ENCERRADA]
