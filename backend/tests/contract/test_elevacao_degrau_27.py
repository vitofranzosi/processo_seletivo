"""O degrau 27: a sequência de convocação de cada Perfil (184, FR-8628).

**Conversão sem invenção**: o acervo se lê `null` — nenhum Edital anterior a publicou. A sequência
publicada se corrige e se retira por Retificação desde a `225` (FR-8631), e continua sem nascer por
ela, com o motivo escrito no contrato.
"""

import pytest

from processo_seletivo.editais.domain.mutabilidade import CONTRATO, PODE_PASSAR_A_EXISTIR, Natureza
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.canonical import SCHEMA_VERSION

pytestmark = pytest.mark.contract


def test_o_degrau_27_le_o_acervo_sem_sequencia():
    anterior = {
        "schemaVersion": 26,
        "profiles": [{"id": "p", "competitionModalities": [], "classificationMilestones": []}],
        "schedule": [],
        "stages": [],
        "sections": [],
        "attachments": [],
        "documentRequirements": [],
    }

    elevado = elevar(anterior)

    assert SCHEMA_VERSION >= 27
    assert elevado["profiles"][0]["convocationSequence"] is None


@pytest.mark.parametrize(
    "caminho", ["convocationSequence/positions", "convocationSequence/endRule"]
)
def test_a_sequencia_publicada_se_retifica(caminho):
    assert CONTRATO[("profiles", caminho)].natureza is Natureza.RETIFICAVEL


def test_a_sequencia_nao_nasce_por_retificacao():
    permitido, _motivo = PODE_PASSAR_A_EXISTIR[("profiles", "convocationSequence")]

    assert permitido is False
