"""A cláusula de validade gerada da regra (187, FR-8906, SC-3101).

A amostra é a dos Editais reais da auditoria de 15/12/2026: seis FIC (6 meses, do resultado
final, prorrogável por igual período, sem dizer quantas vezes) e seis de bolsista (2 anos, da
homologação do resultado final, uma única vez — o 173/2025 sem prorrogação).
"""

import pytest

from processo_seletivo.editais.domain import validade as r
from processo_seletivo.publicacoes.infrastructure import pdf

FIC = ["158/2024", "125/2024", "58/2026", "59/2026", "77/2026", "78/2026"]
BOLSISTA_UMA_VEZ = ["140/2025", "146/2025", "14/2026", "89/2026", "90/2026"]


def regra(marco, quantidade, unidade, prorrogacao):
    return r.montar(marco=marco, quantidade=quantidade, unidade=unidade, prorrogacao=prorrogacao)


@pytest.mark.parametrize("edital", FIC)
def test_os_fic_saem_com_o_resultado_final_e_sem_uma_unica_vez(edital):
    frase = pdf.clausula_da_validade(regra(r.RESULTADO_FINAL, 6, r.MESES, r.VEZES_NAO_DECLARADAS))

    assert frase == (
        "O prazo de validade deste processo seletivo é de 6 (seis) meses, contado a partir da data "
        "da publicação do resultado final, prorrogável por igual período."
    )
    assert "homologação" not in frase
    assert "uma única vez" not in frase


@pytest.mark.parametrize("edital", BOLSISTA_UMA_VEZ)
def test_os_de_bolsista_saem_com_a_homologacao_e_uma_unica_vez(edital):
    frase = pdf.clausula_da_validade(
        regra(r.HOMOLOGACAO_DO_RESULTADO_FINAL, 2, r.ANOS, r.UMA_UNICA_VEZ)
    )

    assert frase == (
        "O prazo de validade deste processo seletivo é de 2 (dois) anos, contado a partir da data "
        "da publicação da homologação do resultado final, podendo ser prorrogado uma única vez, "
        "por igual período."
    )


def test_o_173_sem_prorrogacao_nao_afirma_que_e_improrrogavel():
    frase = pdf.clausula_da_validade(
        regra(r.HOMOLOGACAO_DO_RESULTADO_FINAL, 2, r.ANOS, r.NAO_PREVISTA)
    )

    assert frase.endswith("da publicação da homologação do resultado final.")
    assert "prorrog" not in frase


@pytest.mark.parametrize(
    ("quantidade", "unidade", "trecho"),
    [
        (1, r.MESES, "1 (um) mês"),
        (1, r.ANOS, "1 (um) ano"),
        (12, r.MESES, "12 (doze) meses"),
        (24, r.MESES, "24 (vinte e quatro) meses"),
        (7, r.ANOS, "7 (sete) anos"),
        (17, r.MESES, "17 meses"),
    ],
)
def test_o_prazo_sai_com_o_extenso_que_os_editais_usam(quantidade, unidade, trecho):
    frase = pdf.clausula_da_validade(regra(r.RESULTADO_FINAL, quantidade, unidade, r.NAO_PREVISTA))
    assert f"é de {trecho}," in frase


def test_sem_regra_nao_ha_clausula_nem_prazo_inventado():
    assert pdf.clausula_da_validade(None) is None
    assert pdf.clausula_da_validade({"anchor": "FINAL_RESULT"}) is None


def test_a_clausula_abre_a_secao_antes_do_complemento():
    snapshot = {
        "validity": regra(r.HOMOLOGACAO_DO_RESULTADO_FINAL, 2, r.ANOS, r.UMA_UNICA_VEZ),
        "sections": [],
    }
    norma = pdf.norma_acrescentada("prazo-de-validade", snapshot)

    assert norma == [pdf.clausula_da_validade(snapshot["validity"])]
    assert pdf.norma_acrescentada("prazo-de-validade", {"validity": None}) == []
