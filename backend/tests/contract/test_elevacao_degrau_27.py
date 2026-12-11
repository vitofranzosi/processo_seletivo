"""O degrau 27: a sequência de convocação de cada Perfil (184, FR-8628).

**Conversão sem invenção**: o acervo se lê `null` — nenhum Edital anterior a publicou —, e a
sequência publicada não nasce nem muda por Retificação nesta entrega, com o motivo escrito no
contrato, pelo precedente da `182`.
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
def test_a_sequencia_publicada_nao_se_retifica_nesta_entrega(caminho):
    assert CONTRATO[("profiles", caminho)].natureza is Natureza.NAO_RETIFICAVEL


def test_a_sequencia_nao_nasce_por_retificacao_nesta_entrega():
    permitido, _motivo = PODE_PASSAR_A_EXISTIR[("profiles", "convocationSequence")]

    assert permitido is False
