"""O degrau 32: onde a convocação é publicada, e como a pessoa convocada atende (217, FR-12024).

**Conversão sem invenção**: o acervo se lê "não declarado". Há Editais publicados cujo texto manda
comparecer, e a elevação não lê o texto.
"""

import copy

import pytest

from processo_seletivo.editais.domain.mutabilidade import CONTRATO, RAIZ, Natureza
from processo_seletivo.publicacoes.domain.elevacao import DEGRAUS_DA_RAIZ, DEGRAUS_DE_PERFIL, elevar
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256

pytestmark = pytest.mark.contract


def _conteudo(versao, texto="A pessoa convocada deverá comparecer pessoalmente."):
    return {
        "schemaVersion": versao,
        "profiles": [{"id": "p", "classificationMilestones": []}],
        "sections": [{"key": "convocacao", "content": texto}],
        "schedule": [],
        "stages": [],
        "attachments": [],
        "documentRequirements": [],
    }


@pytest.mark.parametrize("versao", [12, 30, 31])
def test_o_acervo_se_le_nao_declarado_ainda_que_o_texto_mande_comparecer(versao):
    assert SCHEMA_VERSION >= 32
    elevado = elevar(_conteudo(versao))
    assert (elevado["callVenue"], elevado["callVenueAddress"]) == (None, "")
    perfil = elevado["profiles"][0]
    assert (perfil["callAttendance"], perfil["callAttendanceEventId"]) == (None, None)


def test_o_degrau_e_so_a_ausencia():
    assert DEGRAUS_DA_RAIZ[32] == {"callVenue": None, "callVenueAddress": ""}
    assert DEGRAUS_DE_PERFIL[32] == {"callAttendance": None, "callAttendanceEventId": None}


def test_a_elevacao_nao_toca_no_gravado_nem_no_resumo():
    original = _conteudo(31)
    antes, resumo = copy.deepcopy(original), canonical_sha256(original)
    elevar(original)
    assert original == antes and canonical_sha256(original) == resumo


@pytest.mark.parametrize(
    "campo",
    [
        (RAIZ, "callVenue"),
        (RAIZ, "callVenueAddress"),
        ("profiles", "callAttendance"),
        ("profiles", "callAttendanceEventId"),
    ],
)
def test_as_tres_respostas_se_retificam(campo):
    """FR-12023."""
    assert CONTRATO[campo].natureza is Natureza.RETIFICAVEL
