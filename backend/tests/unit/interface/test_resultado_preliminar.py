"""O aviso do resultado que ainda pode mudar (291) — a regra pura, e quem não a lê."""

import re
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import providencias as p
from processo_seletivo.interface import resultado_preliminar as rp
from tests.unit.interface.test_centro_composicao import prov

ATE = datetime(2027, 1, 7, 2, 59, tzinfo=UTC)
ABERTO = rp.compor(natureza="PRELIMINAR", ate=ATE)
ENCERRADO = rp.compor(natureza="PRELIMINAR")


@pytest.mark.parametrize(
    ("fatos", "frase", "aguardar"),
    [
        # A hora é a de Brasília, e não a do banco.
        ({"ate": ATE}, "O prazo para recursos termina em 06/01/2027, às 23h59.", True),
        ({"pendente": True}, "Há recurso sem conclusão.", True),
        # Os dois são verdade ao mesmo tempo, e é o caso comum: alguém recorre, e o prazo corre.
        ({"ate": ATE, "pendente": True}, "às 23h59, e há recurso sem conclusão.", True),
        ({}, "O prazo para recursos terminou, e o resultado definitivo ainda não", False),
        ({"admite_recurso": False}, "O resultado definitivo ainda não foi publicado.", False),
        ({"refeita": True}, "a nova ainda não foi divulgada.", False),
        ({"refeita": True, "ate": ATE}, "termina em 06/01/2027", True),
    ],
)
def test_o_que_se_diz_com_o_preliminar_no_ar(fatos, frase, aguardar):
    aviso = rp.compor(natureza="PRELIMINAR", **fatos)
    assert aviso.titulo == rp.TITULO and frase in aviso.frase and aviso.aguardar is aguardar


def test_sem_divulgacao_so_avisa_onde_ha_recurso_a_correr():
    assert rp.compor(natureza=None).titulo == rp.NAO_DIVULGADO
    assert rp.compor(natureza=None, admite_recurso=False) is None


def test_com_o_definitivo_nada_se_diz():
    assert rp.compor(natureza="DEFINITIVA", ate=ATE, pendente=True) is None


def test_o_mesmo_aviso_se_diz_uma_vez_e_o_que_difere_diz_de_que_lista_e():
    assert rp.juntar([(ABERTO, ["Ampla"]), (ABERTO, ["EP"])]) == [(ABERTO, [])]
    assert rp.juntar([(ABERTO, ["Ampla"]), (ENCERRADO, ["PPP"]), (None, ["PCD"])]) == [
        (ABERTO, ["Ampla"]),
        (ENCERRADO, ["PPP"]),
    ]
    # A que não tem aviso impede dizer que ele vale para todas.
    assert rp.juntar([(ABERTO, ["Ampla"]), (None, ["PCD"])]) == [(ABERTO, ["Ampla"])]


def com_aviso(aviso, lista):
    uma = replace(prov(a.APURACAO), marco_id="m", listas=(lista,))
    return replace(uma, ressalvas=((aviso, (lista,)),))


def test_avisos_diferentes_nao_viram_acoes_diferentes():
    """SC-12701: a linha, a contagem e a chave são as de antes; só o texto separa as listas."""
    [junta] = p.agrupar([com_aviso(ABERTO, "Ampla"), com_aviso(None, "PPP")])
    assert junta.listas == ("Ampla", "PPP")
    assert junta.avisos == [(ABERTO, ["Ampla"])]


def test_o_aviso_nao_tira_a_acao_de_lugar_nem_o_link():
    """FR-19701: recomendação não é espera."""
    sem, com = prov(a.CONVOCACAO), replace(prov(a.CONVOCACAO), ressalvas=((ABERTO, ("x",)),))
    assert (com.grupo, com.url, com.situacao) == (sem.grupo, sem.url, sem.situacao)
    assert p.ordenar([com, sem]) == [com, sem]


def test_nenhum_comando_le_o_aviso():
    """FR-19705: só as telas o importam; o domínio aceita o que aceitava."""
    raiz = Path(rp.__file__).resolve().parents[1]
    leitores = {
        arquivo.relative_to(raiz).as_posix()
        for arquivo in raiz.rglob("*.py")
        if re.search(r"\bresultado_preliminar\b", arquivo.read_text())
    }
    assert {x.split("/")[0] for x in leitores} == {"interface"}, leitores
