"""O que os dois campos dizem sobre onde a pessoa mora (205, FR-10912 a FR-10914)."""

import pytest

from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.api.problems import DomainError


def _recusa(estado, municipio):
    with pytest.raises(DomainError) as recusa:
        residencia.ler(estado, municipio)
    assert (recusa.value.code, recusa.value.status) == ("invalid_residence", 422)
    return recusa.value.detail


def test_o_municipio_sai_com_o_nome_e_o_codigo_da_lista():
    assert residencia.ler("ES", "  serra ").colunas() == {
        "residencia_especie": "MUNICIPIO",
        "residencia_codigo_ibge": "3205002",
        "residencia_municipio": "Serra",
        "residencia_uf": "ES",
    }


@pytest.mark.parametrize("opcao", ["EXTERIOR", "NAO_INFORMADA"])
def test_as_duas_opcoes_sem_municipio_ignoram_o_que_vier_junto(opcao):
    """Sem script, o campo do município continua na tela: o que sobrou nele não é erro (R-006)."""
    assert residencia.ler(opcao, "Serra") == residencia.Resposta(opcao)


def test_nada_escolhido_nao_e_resposta():
    assert residencia.ler("", "") == residencia.Resposta()
    assert residencia.Resposta().especie not in residencia.ESPECIES


@pytest.mark.parametrize(
    ("estado", "municipio", "frase"),
    [
        (
            "ES",
            "Belo Horizonte",
            "Não encontramos esse município em Espírito Santo. Confira o nome ou o estado.",
        ),
        ("ES", "  ", "Informe o município."),
        ("", "Serra", "Escolha o estado em que fica esse município."),
        ("XX", "Serra", "Escolha o estado na lista."),
    ],
)
def test_a_recusa_diz_o_que_fazer(estado, municipio, frase):
    assert _recusa(estado, municipio) == frase


@pytest.mark.parametrize(
    ("resposta", "palavras", "campos"),
    [
        (residencia.ler("ES", "Serra"), "Serra/ES", {"estado": "ES", "municipio": "Serra"}),
        (residencia.ler("EXTERIOR", ""), "Fora do Brasil", {"estado": "EXTERIOR", "municipio": ""}),
        (
            residencia.ler("NAO_INFORMADA", ""),
            "Prefere não informar",
            {"estado": "NAO_INFORMADA", "municipio": ""},
        ),
        (residencia.Resposta(), "", {"estado": "", "municipio": ""}),
    ],
)
def test_o_gravado_volta_igual(resposta, palavras, campos):
    inscricao = Inscricao(**resposta.colunas())

    assert residencia.da_inscricao(inscricao) == resposta
    assert residencia.em_palavras(inscricao) == palavras
    assert resposta.campos() == campos
