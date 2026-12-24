"""O que o documento diz de onde se publica e de como se atende (217, FR-12020 a FR-12022)."""

import re

import pytest

from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    REDACAO_1,
    REDACAO_2,
    REDACAO_3,
    frase_da_convocacao,
    frase_do_atendimento,
)
from tests.unit.editais.test_atendimento_da_convocacao import documento
from tests.unit.publicacoes.test_pdf_documentos_exigidos import _snapshot
from tests.unit.publicacoes.test_pdf_documentos_exigidos import _texto as texto_do_documento

EVENTO = {"id": "e", "description": "Entrega de documentos", "location": "Campus"}


@pytest.mark.parametrize(
    "forma, evento, trecho",
    [
        ("VIA_GPS", None, "atende pela área do candidato, dentro do prazo"),
        ("IN_PERSON", "e", "no local indicado no Cronograma para “Entrega de documentos”"),
        ("IN_PERSON", None, "pessoalmente, no local e no prazo indicados na convocação"),
        ("OTHER_CHANNEL", "e", "pelo canal indicado no Cronograma para “Entrega de documentos”"),
        ("OTHER_CHANNEL", None, "pelo canal indicado na convocação"),
        ("NOTHING", None, "não precisa tomar nenhuma providência"),
        ("STATED_IN_CALL", None, "será dito em cada convocação"),
        (None, None, ""),
    ],
)
def test_uma_frase_por_resposta(forma, evento, trecho):
    frase = frase_do_atendimento(
        {"callAttendance": forma, "callAttendanceEventId": evento}, [EVENTO]
    )
    assert trecho in frase and bool(frase) == bool(forma)


def test_o_evento_que_sobrou_de_outra_resposta_nao_aparece():
    perfil = {"callAttendance": "NOTHING", "callAttendanceEventId": "e"}
    assert "Entrega" not in frase_do_atendimento(perfil, [EVENTO])


@pytest.mark.parametrize("redacao", [REDACAO_1, REDACAO_2, REDACAO_3])
def test_sem_lugar_declarado_a_frase_e_a_de_antes(redacao):
    """FR-12022."""
    for forma in ("PUBLICATION", "INDIVIDUAL_MESSAGE", None):
        assert frase_da_convocacao(forma, redacao=redacao) == frase_da_convocacao(
            forma, redacao=redacao, lugar="", endereco=""
        )
    assert "deste processo seletivo" not in frase_da_convocacao("PUBLICATION", redacao=redacao)


def test_o_lugar_entra_na_frase_da_publicacao():
    assert frase_da_convocacao("PUBLICATION", lugar="GPS").endswith(
        "por publicação, na página deste processo seletivo."
    )
    assert frase_da_convocacao(
        "PUBLICATION", lugar="OTHER", endereco="https://cefor.ifes.edu.br/selecao."
    ).endswith("por publicação em https://cefor.ifes.edu.br/selecao.")
    assert "página" not in frase_da_convocacao("INDIVIDUAL_MESSAGE", lugar="GPS")


NA_AREA = "são apresentados na área do candidato dentro do prazo dela"
NO_BALCAO = "são entregues pessoalmente dentro do prazo dela"


def _texto(forma, *, so_o_primeiro=False):
    """O documento do Edital com um documento na convocação, e a resposta nos três Perfis."""
    conteudo = _snapshot([documento()])
    conteudo["matriculationRequest"] = None
    for posicao, perfil in enumerate(conteudo["profiles"]):
        perfil["callAttendanceEventId"] = None
        perfil["callAttendance"] = forma if posicao == 0 or not so_o_primeiro else "VIA_GPS"
    return re.sub(r"\s+", " ", texto_do_documento(conteudo))


def test_a_frase_dos_documentos_acompanha_a_resposta():
    """FR-12021: o Edital que manda entregar no balcão dizia que os documentos iam pelo portal."""
    assert NA_AREA in _texto(None)
    assert NA_AREA in _texto("VIA_GPS")
    presencial = _texto("IN_PERSON")
    assert NO_BALCAO in presencial and NA_AREA not in presencial
    outro = _texto("OTHER_CHANNEL")
    assert "apresentados pelo canal indicado" in outro and NA_AREA not in outro


def test_perfis_com_respostas_diferentes():
    texto = _texto("IN_PERSON", so_o_primeiro=True)
    assert "do modo dito para cada Perfil" in texto
    assert texto.count("Documentos exigidos na convocação") == 1
