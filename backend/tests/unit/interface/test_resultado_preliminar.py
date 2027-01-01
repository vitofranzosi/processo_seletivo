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
ABERTO, PENDENTE = {"ate": ATE, "razao": ""}, {"ate": None, "razao": ""}


@pytest.mark.parametrize(
    ("natureza", "espera", "admite", "titulo", "trecho", "aguardar"),
    [
        # A hora é a de Brasília, e não a do banco.
        ("PRELIMINAR", ABERTO, True, rp.TITULO, "termina em 06/01/2027, às 23h59.", True),
        ("PRELIMINAR", PENDENTE, True, rp.TITULO, "Há recurso sem conclusão.", True),
        ("PRELIMINAR", None, True, rp.TITULO, "O prazo para recursos terminou", False),
        ("PRELIMINAR", None, False, rp.TITULO, "O resultado definitivo ainda não", False),
        (None, None, True, rp.NAO_DIVULGADO, "só começa com a divulgação", True),
    ],
)
def test_o_que_se_diz_em_cada_situacao(natureza, espera, admite, titulo, trecho, aguardar):
    aviso = rp.compor(natureza=natureza, espera=espera, admite_recurso=admite)
    assert aviso.titulo == titulo and trecho in aviso.frase and aviso.aguardar is aguardar


@pytest.mark.parametrize(("natureza", "admite"), [("DEFINITIVA", True), (None, False)])
def test_com_o_definitivo_ou_sem_recurso_a_correr_nada_se_diz(natureza, admite):
    assert rp.compor(natureza=natureza, espera=ABERTO, admite_recurso=admite) is None


def test_o_mesmo_aviso_se_diz_uma_vez_e_o_que_difere_diz_de_que_lista_e(monkeypatch):
    aberto = rp.compor(natureza="PRELIMINAR", espera=ABERTO, admite_recurso=True)
    fechado = rp.compor(natureza="PRELIMINAR", espera=None, admite_recurso=True)
    por_lista = {None: aberto, "ep": aberto, "ppp": fechado, "pcd": None}
    monkeypatch.setattr(rp, "da_lista", lambda edital, marco, lista, at=None: por_lista[lista])
    assert rp.das_listas(None, {}, [(None, "Ampla"), ("ep", "EP")]) == [(aberto, [])]
    assert rp.das_listas(None, {}, [(None, "Ampla"), ("ppp", "PPP"), ("pcd", "PCD")]) == [
        (aberto, ["Ampla"]),
        (fechado, ["PPP"]),
    ]


def test_o_aviso_nao_tira_a_acao_de_lugar_nem_o_link():
    """FR-19701: recomendação não é espera."""
    aviso = rp.compor(natureza="PRELIMINAR", espera=ABERTO, admite_recurso=True)
    sem, com = prov(a.CONVOCACAO), replace(prov(a.CONVOCACAO), ressalva=aviso)
    assert (com.grupo, com.url, com.situacao) == (sem.grupo, sem.url, sem.situacao)
    assert p.ordenar([com, sem]) == [com, sem]


def test_o_aviso_de_uma_lista_nao_vira_o_de_todas():
    aviso = rp.compor(natureza="PRELIMINAR", espera=ABERTO, admite_recurso=True)
    uma = replace(prov(a.APURACAO), marco_id="m")
    assert len(p.agrupar([uma, uma])) == 1
    assert len(p.agrupar([uma, replace(uma, ressalva=aviso)])) == 2


def test_nenhum_comando_le_o_aviso():
    """FR-19705: só as telas o importam; o domínio aceita o que aceitava."""
    raiz = Path(rp.__file__).resolve().parents[1]
    leitores = {
        arquivo.relative_to(raiz).as_posix()
        for arquivo in raiz.rglob("*.py")
        if re.search(r"\bresultado_preliminar\b", arquivo.read_text())
    }
    assert {x.split("/")[0] for x in leitores} == {"interface"}, leitores
