"""O degrau 29: a regra de validade do processo seletivo, na raiz (187, FR-8903).

**Conversão sem invenção**: o acervo se lê `null` — "não estruturada" —, e nada se infere do texto
da seção. A regra é retificável e pode nascer por Retificação no Edital legado (FR-8940).
"""

import pytest

from processo_seletivo.editais.domain.mutabilidade import (
    CONTRATO,
    PODE_PASSAR_A_EXISTIR,
    RAIZ,
    Natureza,
)
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.canonical import SCHEMA_VERSION

pytestmark = pytest.mark.contract


def _anterior(versao, **raiz):
    return {
        "schemaVersion": versao,
        "profiles": [],
        "schedule": [],
        "stages": [],
        "sections": [
            {
                "key": "prazo-de-validade",
                "content": "A validade deste processo seletivo será de 06 (seis) meses.",
            }
        ],
        "attachments": [],
        "documentRequirements": [],
        **raiz,
    }


def test_o_degrau_29_le_o_acervo_como_nao_estruturado():
    elevado = elevar(_anterior(28))

    assert SCHEMA_VERSION >= 29
    # O texto diz seis meses, e a regra continua nula: nada se extrai da prosa.
    assert elevado["validity"] is None


def test_a_regra_publicada_atravessa_a_elevacao_intacta():
    regra = {
        "anchor": "FINAL_RESULT_HOMOLOGATION",
        "duration": {"amount": 2, "unit": "YEARS"},
        "extension": "ONCE",
    }

    elevado = elevar(_anterior(SCHEMA_VERSION, validity=regra))

    assert elevado["validity"] == regra


@pytest.mark.parametrize(
    "caminho",
    ["validity/anchor", "validity/duration/amount", "validity/duration/unit", "validity/extension"],
)
def test_os_quatro_campos_sao_retificaveis(caminho):
    assert CONTRATO[(RAIZ, caminho)].natureza is Natureza.RETIFICAVEL


def test_a_regra_pode_nascer_por_retificacao_no_edital_legado():
    permitido, motivo = PODE_PASSAR_A_EXISTIR[(RAIZ, "validity")]

    assert permitido is True
    assert motivo
