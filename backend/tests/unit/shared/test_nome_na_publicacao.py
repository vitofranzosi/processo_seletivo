"""O nome da pessoa como o ato público o escreve (revisão de 22/12 da 017, 148, 149 e 167)."""

import unicodedata

import pytest

from processo_seletivo.divulgacao.domain.inscricoes import chave_de_ordem
from processo_seletivo.publicacoes.domain import grafia
from processo_seletivo.shared.texto import nome_na_publicacao


@pytest.mark.parametrize(
    ("cadastrado", "publicado"),
    [
        ("Maria da Silva", "MARIA DA SILVA"),
        ("joão de souza", "JOÃO DE SOUZA"),
        ("Ana Cláudia Gonçalves", "ANA CLÁUDIA GONÇALVES"),
        ("Íris D'Ávila Sant'Anna-Müller", "ÍRIS D'ÁVILA SANT'ANNA-MÜLLER"),
        ("  maria   da\tsilva ", "MARIA DA SILVA"),
        ("JOÃO DE SOUZA", "JOÃO DE SOUZA"),
        ("", ""),
        (None, ""),
    ],
)
def test_maiusculas_com_o_acento_e_um_espaco_so(cadastrado, publicado):
    assert nome_na_publicacao(cadastrado) == publicado


def test_o_acento_digitado_em_duas_partes_sai_como_uma_letra():
    """O macOS e alguns teclados mandam "a" + til; o PDF só tem o "Ã" inteiro (`grafia`)."""
    em_partes = unicodedata.normalize("NFD", "joão conceição")

    assert nome_na_publicacao(em_partes) == "JOÃO CONCEIÇÃO"


def test_toda_letra_acentuada_do_portugues_tem_maiuscula_na_fonte_do_documento():
    assert grafia.sem_grafia(nome_na_publicacao("áàâãéêíóôõúüçñ")) == []


def test_a_grafia_nao_muda_a_ordem_dos_nomes():
    nomes = ["érica souza", "Ana Lima", "ana lima", "Ícaro Reis", "ÁLVARO DIAS", "Zélia"]
    pares = [(nome, f"INS-{posicao}") for posicao, nome in enumerate(nomes)]

    antes = [protocolo for nome, protocolo in sorted(pares, key=lambda par: chave_de_ordem(*par))]
    depois = [
        protocolo
        for nome, protocolo in sorted(
            pares, key=lambda par: chave_de_ordem(nome_na_publicacao(par[0]), par[1])
        )
    ]

    assert depois == antes
