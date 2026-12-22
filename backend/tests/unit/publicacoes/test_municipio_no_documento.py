"""O que o Edital em PDF diz sobre o município do candidato (205, FR-10906, SC-4702)."""

import pytest

from processo_seletivo.editais.domain.validation import validate_for_publication
from processo_seletivo.publicacoes.infrastructure.pdf import norma_acrescentada
from tests.unit.publicacoes.test_pdf import documento, snapshot, texto_de

NA_INSCRICAO = (
    "No ato da inscrição, a pessoa informa o município e o estado em que reside, ou declara que "
    "prefere não informar. A informação destina-se a conhecer a distribuição geográfica dos "
    "inscritos e não interfere na classificação."
)
NO_REQUERIMENTO = (
    "O município e o estado informados no Requerimento de Matrícula destinam-se também a conhecer "
    "a distribuição geográfica dos inscritos e não interferem na classificação."
)


def _texto(**campos):
    return " ".join(texto_de(documento(snapshot(**campos))).split())


def _requerimento(momento):
    return {"moment": momento, "declarationText": "Declaro que é verdade."}


@pytest.mark.parametrize("requerimento", [None, _requerimento("AT_CALL")])
def test_perguntado_na_inscricao(requerimento):
    texto = _texto(requestsResidenceMunicipality=True, matriculationRequest=requerimento)

    assert texto.count(NA_INSCRICAO) == 1
    assert NO_REQUERIMENTO not in texto


def test_perguntado_no_requerimento():
    texto = _texto(
        requestsResidenceMunicipality=True, matriculationRequest=_requerimento("AT_ENROLLMENT")
    )

    assert texto.count(NO_REQUERIMENTO) == 1
    assert NA_INSCRICAO not in texto


@pytest.mark.parametrize("requerimento", [None, _requerimento("AT_ENROLLMENT")])
def test_com_nao_o_documento_e_igual_ao_de_quem_nao_declara(requerimento):
    """O mesmo arquivo, byte a byte: o "não" não deixa rastro no documento."""
    com_nao = documento(
        snapshot(requestsResidenceMunicipality=False, matriculationRequest=requerimento)
    )

    assert com_nao == documento(snapshot(matriculationRequest=requerimento))


def test_a_etapa_conteudo_mostra_a_frase_que_o_documento_acrescenta():
    assert NA_INSCRICAO in norma_acrescentada(
        "inscricao", snapshot(requestsResidenceMunicipality=True)
    )


@pytest.mark.parametrize("valor", ["sim", 1, None])
def test_outro_tipo_de_valor_nao_publica(valor):
    achados = validate_for_publication(snapshot(requestsResidenceMunicipality=valor))

    assert "requestsResidenceMunicipality" in [achado.path for achado in achados]


@pytest.mark.parametrize("campos", [{}, {"requestsResidenceMunicipality": True}])
def test_ausente_ou_declarada_a_forma_passa(campos):
    achados = validate_for_publication(snapshot(**campos))

    assert "requestsResidenceMunicipality" not in [achado.path for achado in achados]
