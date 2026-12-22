"""A lista oficial de municípios e a busca por estado e nome (205, FR-10913, D-004)."""

import json

import pytest

from processo_seletivo.shared import municipios


def _arquivo():
    return json.loads(municipios.ARQUIVO.read_text(encoding="utf-8"))["estados"]


def test_a_lista_tem_os_27_estados_e_os_5571_municipios():
    estados = _arquivo()

    assert len(estados) == 27
    assert sum(len(estado["municipios"]) for estado in estados) == 5571


def test_nenhum_nome_normalizado_se_repete_no_mesmo_estado():
    """É o que faz estado e nome bastarem para achar o município, sem pedir código a ninguém."""
    for estado in _arquivo():
        nomes = [municipios.normalizado(nome) for _, nome in estado["municipios"]]
        assert len(nomes) == len(set(nomes)), estado["uf"]


def test_os_codigos_tem_sete_digitos_e_sao_unicos():
    codigos = [codigo for estado in _arquivo() for codigo, _ in estado["municipios"]]

    assert all(len(codigo) == 7 and codigo.isdigit() for codigo in codigos)
    assert len(codigos) == len(set(codigos))


def test_os_estados_vem_por_extenso_e_em_ordem():
    pares = municipios.estados()

    assert ("ES", "Espírito Santo") in pares
    nomes = [municipios.normalizado(nome) for _, nome in pares]
    assert nomes == sorted(nomes)
    assert municipios.nome_do_estado("ES") == "Espírito Santo"
    assert municipios.nome_do_estado("XX") == ""


@pytest.mark.parametrize(
    "digitado", ["Vitória", "vitoria", "  VITÓRIA ", "Vito\u0301ria"], ids=range(4)
)
def test_a_busca_ignora_acento_caixa_e_espaco(digitado):
    achado = municipios.encontrar("ES", digitado)

    assert (achado.codigo_ibge, achado.nome, achado.uf) == ("3205309", "Vitória", "ES")
    assert achado.rotulo == "Vitória/ES"


def test_espaco_repetido_no_meio_do_nome_nao_impede():
    assert municipios.encontrar("ES", "Vila   Velha").codigo_ibge == "3205200"


@pytest.mark.parametrize(
    "digitado", ["Machadinho D'Oeste", "machadinho d’oeste", "Machadinho D Oeste"]
)
def test_o_apostrofo_nao_impede(digitado):
    assert municipios.encontrar("RO", digitado) is not None


def test_o_mesmo_nome_em_estados_diferentes_e_outro_municipio():
    codigos = {
        municipios.encontrar(uf, "Bom Jesus").codigo_ibge for uf in ("PB", "PI", "RN", "RS", "SC")
    }

    assert len(codigos) == 5


@pytest.mark.parametrize(
    ("uf", "nome"),
    [
        ("ES", "Bom Jesus"),
        ("ES", "Serrra"),
        ("ES", ""),
        ("", "Serra"),
        ("XX", "Serra"),
        (None, None),
    ],
)
def test_o_que_nao_esta_na_lista_nao_e_encontrado(uf, nome):
    assert municipios.encontrar(uf, nome) is None
