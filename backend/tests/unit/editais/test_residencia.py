"""Onde o Edital pergunta o município, e a frase que ele publica (205, R-010)."""

import pytest

from processo_seletivo.editais.domain import residencia


def _conteudo(solicita, momento):
    return {
        "requestsResidenceMunicipality": solicita,
        "matriculationRequest": {"moment": momento} if momento else None,
    }


@pytest.mark.parametrize(
    ("solicita", "momento", "onde"),
    [
        (False, None, residencia.EM_LUGAR_NENHUM),
        (False, "AT_ENROLLMENT", residencia.EM_LUGAR_NENHUM),
        (False, "AT_CALL", residencia.EM_LUGAR_NENHUM),
        (True, "AT_ENROLLMENT", residencia.NO_REQUERIMENTO),
        (True, "AT_CALL", residencia.NA_INSCRICAO),
        (True, None, residencia.NA_INSCRICAO),
    ],
)
def test_onde_se_pergunta(solicita, momento, onde):
    assert residencia.onde_se_pergunta(_conteudo(solicita, momento)) == onde


@pytest.mark.parametrize("conteudo", [None, {}, {"requestsResidenceMunicipality": None}])
def test_o_conteudo_que_nao_declara_nao_pergunta(conteudo):
    """O Edital anterior à feature, lido como foi gravado (FR-10905)."""
    assert residencia.onde_se_pergunta(conteudo) == residencia.EM_LUGAR_NENHUM
    assert residencia.frase_publicada(conteudo) is None


@pytest.mark.parametrize("valor", ["true", "sim", 1, "nao"])
def test_so_o_verdadeiro_diz_que_sim(valor):
    assert residencia.solicita({"requestsResidenceMunicipality": valor}) is False


def test_as_duas_frases_dizem_a_finalidade_e_que_nao_interfere():
    for momento in ("AT_ENROLLMENT", None):
        frase = residencia.frase_publicada(_conteudo(True, momento))
        assert "distribuição geográfica dos inscritos" in frase
        assert "não interfere" in frase


def test_a_frase_da_inscricao_diz_que_se_pode_nao_informar():
    assert "prefere não informar" in residencia.frase_publicada(_conteudo(True, "AT_CALL"))
    assert "prefere" not in residencia.frase_publicada(_conteudo(True, "AT_ENROLLMENT"))


@pytest.mark.parametrize(
    ("solicita", "momento", "resumo"),
    [
        (True, None, "Solicitados na inscrição"),
        (True, "AT_ENROLLMENT", "Solicitados no Requerimento de Matrícula"),
        (False, "AT_ENROLLMENT", "Não solicitados"),
    ],
)
def test_o_resumo_da_revisao(solicita, momento, resumo):
    assert residencia.resumo(_conteudo(solicita, momento)) == resumo
