"""O aviso do resultado que ainda pode mudar (291) — a regra pura, e quem não a lê."""

import re
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from django.template.loader import render_to_string

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades, centro
from processo_seletivo.interface import providencias as p
from processo_seletivo.interface import resultado_preliminar as rp
from tests.unit.interface.test_centro_composicao import prov

ATE = datetime(2027, 1, 7, 2, 59, tzinfo=UTC)
ABERTO = rp.compor(natureza="PRELIMINAR", prazo=ATE)
ENCERRADO = rp.compor(natureza="PRELIMINAR")


@pytest.mark.parametrize(
    ("fatos", "frase", "aguardar"),
    [
        # A hora é a de Brasília, e não a do banco.
        ({"prazo": ATE}, "O prazo para recursos termina em 06/01/2027, às 23h59.", True),
        ({"pendente": True}, "Há recurso sem conclusão.", True),
        # Os dois são verdade ao mesmo tempo, e é o caso comum: alguém recorre, e o prazo corre.
        ({"prazo": ATE, "pendente": True}, "às 23h59, e há recurso sem conclusão.", True),
        ({}, "O prazo para recursos terminou, e o resultado definitivo ainda não", False),
        ({"admite_recurso": False}, "O resultado definitivo ainda não foi publicado.", False),
        ({"refeita": True}, "a nova ainda não foi divulgada.", False),
        ({"refeita": True, "prazo": ATE}, "termina em 06/01/2027", True),
    ],
)
def test_o_que_se_diz_com_o_preliminar_no_ar(fatos, frase, aguardar):
    aviso = rp.compor(natureza="PRELIMINAR", **fatos)
    assert aviso.titulo == rp.TITULO and frase in aviso.frase and aviso.aguardar is aguardar


def test_sem_divulgacao_so_avisa_onde_ha_recurso_a_correr():
    assert rp.compor(natureza=None).titulo == rp.NAO_DIVULGADO
    assert rp.compor(natureza=None, admite_recurso=False) is None


def test_com_o_definitivo_nada_se_diz():
    assert rp.compor(natureza="DEFINITIVA", prazo=ATE, pendente=True) is None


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


def test_a_tabela_por_lista_nao_se_divide_por_causa_do_aviso():
    """A tabela não mostra o aviso: duas linhas iguais não diriam por que são duas."""
    assert a.Celula(a.PENDENTE, ressalva=ABERTO) == a.Celula(a.PENDENTE)


def test_o_mesmo_ato_com_numero_em_duas_listas_sao_duas_atividades():
    """Minhas atividades junta pela chave, e a segunda lista sumia com o aviso dela."""
    marco, perfil = {"id": str(uuid4())}, {"id": "p", "name": "Técnico"}
    leitor = SimpleNamespace(
        edital=SimpleNamespace(id=uuid4(), status="PUBLICADO"),
        alcance=SimpleNamespace(
            consulta=True, publica=False, pode=lambda _: False, retifica=False, conduz=True
        ),
        providencias=[],
        e_sua=lambda *_: True,
        pode_praticar=lambda *_: True,
    )
    for lista in ("Ampla", "PPP"):
        celula = a.Celula(a.PENDENTE, natureza=a.CONVOCACAO, ato="Convocar 3 titulares")
        a._Leitor._acrescentar(leitor, celula, onde="x", marco=marco, perfil=perfil, lista=lista)
    linhas = [atividades.Linha(x, leitor.edital, (), "", 0) for x in leitor.providencias]
    assert len(atividades.fundir(linhas)) == 2
    # Sem número e à espera por razões diferentes, o Centro também mostra duas.
    leitor.providencias.clear()
    for lista in ("Ampla", "PPP"):
        espera = a.Celula(a.AGUARDA, natureza=a.CORTE, ato="Definir", razao=f"espera da {lista}")
        a._Leitor._acrescentar(leitor, espera, onde="x", marco=marco, perfil=perfil, lista=lista)
    esperas = [atividades.Linha(x, leitor.edital, (), "", 0) for x in leitor.providencias]
    assert len(p.agrupar(leitor.providencias)) == len(atividades.fundir(esperas)) == 2
    # As bases da mesma pessoa sobre o mesmo ato continuam numa linha só.
    assert len(atividades.fundir([linhas[0], linhas[0]])) == 1


def test_a_lista_sem_ato_faz_o_aviso_dizer_de_qual_ele_fala(monkeypatch):
    monkeypatch.setattr(rp, "da_lista", lambda *_, **__: ABERTO)
    assert rp.das_listas(None, {}, [("l", "PPP")]) == [(ABERTO, [])]
    assert rp.das_listas(None, {}, [("l", "PPP")], sem_ato=["Ampla"]) == [(ABERTO, ["PPP"])]


def test_sem_ninguem_livre_na_fila_o_centro_nao_diz_que_se_convoca():
    """FR-19704: a tela da convocação também não avisa (223)."""
    fatos = {"apuracao": a.Celula(a.FEITO), "faltando": 1, "fila": 2, "url": "/c/"}
    _, livres = a.situacoes_da_convocacao(fatos)
    _, presas = a.situacoes_da_convocacao({**fatos, "ha_quem_chamar": False})
    [livre] = [x for x in livres if x.condicional]
    [presa] = [x for x in presas if x.condicional]
    assert livre.convoca and not presa.convoca


def test_o_mesmo_ato_em_muitas_vagas_diz_em_quantas_e_o_aviso_inteiro_em_cada_uma():
    def linha(lugar, avisos):
        primeira = SimpleNamespace(p=SimpleNamespace(url="/x/", ate=None), no_gps="", paralela="")
        return SimpleNamespace(primeira=primeira, onde=lugar, quantas=1, avisos=avisos)

    linhas = (linha("Vitória", [(ABERTO, ["PPP"]), (ENCERRADO, ["Ampla"])]), linha("Serra", []))
    acao = centro.MesmoAto(linhas=linhas)
    acao = SimpleNamespace(
        linhas=linhas,
        titulo="Definir",
        primeira=linhas[0].primeira,
        quantas=2,
        quantas_com_aviso=acao.quantas_com_aviso,
    )
    corpo = render_to_string("interface/_acoes_do_centro.html", {"acoes": [("Vagas", [acao])]})
    fechado, aberto = corpo.split("<details")
    assert "Em 1 de 2, o resultado ainda não é definitivo." in fechado
    assert "Resultado preliminar: PPP." in aberto and ABERTO.frase in aberto
    assert "Resultado preliminar: Ampla." in aberto and ENCERRADO.frase in aberto


def test_nenhum_comando_le_o_aviso():
    """FR-19705: só as telas o importam; o domínio aceita o que aceitava."""
    raiz = Path(rp.__file__).resolve().parents[1]
    leitores = {
        arquivo.relative_to(raiz).as_posix()
        for arquivo in raiz.rglob("*.py")
        if re.search(r"\bresultado_preliminar\b", arquivo.read_text())
    }
    assert {x.split("/")[0] for x in leitores} == {"interface"}, leitores
