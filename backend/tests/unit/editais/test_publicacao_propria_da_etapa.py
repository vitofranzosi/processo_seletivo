import pytest

from processo_seletivo.editais.domain.etapas import StageValidationError, validate_stage
from processo_seletivo.interface.revisao import _etapa


def test_etapa_decisoria_restrita_pode_declarar_publicacao_propria_sem_classificar():
    etapa = {
        "name": "Entrevista",
        "forma": "DECISORIA",
        "classificatory": False,
        "ownResultPublication": True,
        "modalityCodes": ["PPI"],
    }
    validate_stage(etapa, event_ids=frozenset())
    assert "A etapa terá publicação própria de resultado." in repr(_etapa(etapa, {}))


@pytest.mark.parametrize(("forma", "modalidades"), [("PONTUADA", ["PPI"]), ("DECISORIA", None)])
def test_publicacao_propria_exige_etapa_decisoria_restrita(forma, modalidades):
    etapa = {
        "name": "Entrevista",
        "forma": forma,
        "modalityCodes": modalidades,
        "ownResultPublication": True,
    }
    with pytest.raises(StageValidationError, match="publicação própria"):
        validate_stage(etapa, event_ids=frozenset())
