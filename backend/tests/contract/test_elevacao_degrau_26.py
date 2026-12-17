import pytest

from processo_seletivo.editais.domain.mutabilidade import (
    CONTRATO,
    PODE_PASSAR_A_EXISTIR,
    Natureza,
)
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.canonical import SCHEMA_VERSION

pytestmark = pytest.mark.contract


def test_o_degrau_26_preserva_a_ausencia_da_regra_e_da_finalidade():
    anterior = {
        "schemaVersion": 25,
        "profiles": [],
        "schedule": [],
        "stages": [],
        "sections": [],
        "attachments": [],
        "documentRequirements": [{"id": "documento"}],
    }

    elevado = elevar(anterior)

    assert SCHEMA_VERSION >= 26
    assert elevado["coincidentCpfRule"] is None
    assert elevado["documentRequirements"][0]["identityEvidenceKind"] is None


@pytest.mark.parametrize(
    ("caminho", "natureza"),
    [
        ("coincidentCpfRule/evidenceEventId", Natureza.NAO_RETIFICAVEL),
        ("coincidentCpfRule/reviewEventId", Natureza.NAO_RETIFICAVEL),
        # 193 (FR-9504): os dois textos deixaram de governar algo e não se corrigem mais.
        ("coincidentCpfRule/institutionalEmail", Natureza.NAO_RETIFICAVEL),
        ("coincidentCpfRule/instructions", Natureza.NAO_RETIFICAVEL),
        ("coincidentCpfRule/retentionDays", Natureza.NAO_RETIFICAVEL),
        ("coincidentCpfRule/effectiveRegistrationRule", Natureza.NAO_RETIFICAVEL),
    ],
)
def test_a_regra_tem_mutabilidade_explicita(caminho, natureza):
    assert CONTRATO[("raiz", caminho)].natureza is natureza


def test_a_finalidade_do_documento_nao_e_reinterpretada_por_retificacao():
    assert (
        CONTRATO[("documentRequirements", "identityEvidenceKind")].natureza
        is Natureza.NAO_RETIFICAVEL
    )


def test_a_regra_nao_nasce_por_retificacao_nesta_entrega():
    permitido, _motivo = PODE_PASSAR_A_EXISTIR[("raiz", "coincidentCpfRule")]

    assert permitido is False
