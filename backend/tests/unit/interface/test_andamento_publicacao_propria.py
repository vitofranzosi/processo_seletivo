"""A publicação própria no mapa do Edital (185, FR-8715, SC-3028, D-006).

A Etapa que declara publicação própria é esperada pela própria declaração — os atos dela leem o
resultado —, e não "sem efeito no GPS". A célula da publicação repete a recusa da tela que publica:
sem recusa, publicar é pendente para quem publica; com prazo correndo ou recurso por concluir,
aguarda; sem convocação ou resultado consolidado, vem depois.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from processo_seletivo.interface import andamento as a
from tests.unit.interface.test_andamento_composicao import conteudo, etapa, sorteio

ZONA = ZoneInfo("America/Sao_Paulo")


def verificacao(**extra):
    return etapa(
        "v",
        "Heteroidentificação",
        2,
        forma="DECISORIA",
        eliminatoria=True,
        modalityCodes=["PPI"],
        **extra,
    )


def test_a_etapa_com_publicacao_propria_e_esperada_mesmo_sem_marco_que_a_leia():
    """O sorteio sem Etapa deixava a verificação "sem efeito no GPS" — e era o mapa que mentia."""
    com = conteudo([verificacao(ownResultPublication=True)], [sorteio()])
    sem = conteudo([verificacao(ownResultPublication=False)], [sorteio()])

    assert a.expectativa_das_etapas(com) == {"v": a.ESPERADA}
    assert a.expectativa_das_etapas(sem) == {"v": a.SEM_EFEITO}


def test_a_publicacao_propria_nao_puxa_as_etapas_anteriores():
    """D-006: nada indica que a análise anterior filtre quem chega à verificação."""
    c = conteudo(
        [etapa("a", "Análise", 1, forma="DECISORIA"), verificacao(ownResultPublication=True)],
        [sorteio()],
    )

    assert a.expectativa_das_etapas(c) == {"a": a.SEM_EFEITO, "v": a.ESPERADA}


def _celula(**fatos):
    return a.situacao_da_publicacao_propria({"nome": "Heteroidentificação", "url": "/u", **fatos})


def test_sem_recusa_publicar_a_preliminar_e_de_quem_publica():
    celula = _celula(vigente=None, recusa=None)

    assert (celula.situacao, celula.responsavel, celula.natureza) == (
        a.PENDENTE,
        a.PUBLICA,
        a.PUBLICAR_ETAPA,
    )
    assert celula.ato == "Publicar o resultado preliminar de Heteroidentificação"
    assert celula.url == "/u"


def test_com_a_preliminar_vigente_o_proximo_ato_e_a_definitiva_e_espera_o_prazo():
    ate = datetime(2026, 12, 11, 11, 58, tzinfo=ZONA)

    celula = _celula(
        vigente="PRELIMINAR",
        recusa=("recurso_da_etapa_em_curso", "Aguarde o encerramento do prazo de recurso."),
        recurso_ate=ate,
    )

    assert celula.situacao == a.AGUARDA
    assert celula.ato == "Publicar o resultado definitivo de Heteroidentificação"
    assert celula.ate == ate
    assert "até 11/12/2026" in celula.razao


def test_recurso_por_julgar_tambem_aguarda_com_a_razao():
    celula = _celula(vigente="PRELIMINAR", recusa=("recurso_da_etapa_pendente", "Conclua."))

    assert celula.situacao == a.AGUARDA
    assert "recurso ou reavaliação" in celula.razao


@pytest.mark.parametrize(
    "codigo", ["etapa_sem_convocacao", "etapa_sem_convocados", "etapa_com_resultado_pendente"]
)
def test_antes_da_convocacao_e_dos_resultados_a_publicacao_vem_depois(codigo):
    """A presidência vê o que falta pela distribuição; quem publica não tem o que fazer ainda."""
    celula = _celula(vigente=None, recusa=(codigo, "x"))

    assert celula.situacao == a.DEPOIS
    assert not celula.em_aberto


def test_a_definitiva_publicada_encerra_e_outra_recusa_impede_com_a_frase_da_tela():
    assert _celula(vigente="DEFINITIVA", recusa=None).situacao == a.FEITO
    impedida = _celula(vigente=None, recusa=("edital_inativo", "O Edital precisa estar publicado."))
    assert impedida.situacao == a.IMPEDIDO
    assert impedida.razao.startswith("O Edital precisa estar publicado")
