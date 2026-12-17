"""O Kit, o Assistente e a linha da gestão dizem a suspensão (194, FR-9652, FR-9653, FR-9657)."""

from datetime import datetime, timedelta

from processo_seletivo.inscricoes.domain.periodo import (
    ENCERRADO,
    SUSPENSO,
    Periodo,
)
from processo_seletivo.shared.tempo import ZONA

AGORA = datetime(2027, 1, 8, 12, tzinfo=ZONA)
SUSPENSA = Periodo(
    SUSPENSO, AGORA - timedelta(days=3), AGORA + timedelta(days=9), suspensa_desde=AGORA
)


def test_o_kit_sai_de_circulacao_com_frase_propria():
    from processo_seletivo.portal.ficha import SEM_MATERIAL, _modo

    modo, motivo = _modo(SUSPENSA, None)

    assert modo == SEM_MATERIAL
    assert motivo.startswith("Inscrições suspensas desde 08/01/2027")
    assert "não deve circular" in motivo


def test_o_assistente_diz_suspensas_e_aponta_o_documento():
    from processo_seletivo.duvidas.domain import explicacao

    frase = explicacao.inscricoes(SUSPENSA, "05/01/2027", "17/01/2027")

    assert frase.startswith("As inscrições estão suspensas desde 08/01/2027")
    assert "Edital e documentos" in frase
    assert "abertas" not in frase


def test_o_assistente_diz_a_suspensao_que_encerrou_sem_retomada():
    """`QE-2` da 194: as duas coisas, e não só "terminou"."""
    from processo_seletivo.duvidas.domain import explicacao

    periodo = Periodo(ENCERRADO, AGORA - timedelta(days=9), AGORA, suspensa_desde=AGORA)

    frase = explicacao.inscricoes(periodo, "30/12/2026", "08/01/2027")

    assert "foram suspensas em 08/01/2027" in frase
    assert "sem retomada" in frase


def _cronograma_com_prova():
    return {
        "schedule": [
            {
                "id": "p",
                "order": 1,
                "description": "Inscrições",
                "startAt": (AGORA - timedelta(days=3)).isoformat(),
                "endAt": (AGORA + timedelta(days=9)).isoformat(),
                "isRegistrationPeriod": True,
            },
            {
                "id": "x",
                "order": 2,
                "description": "Prova",
                "startAt": (AGORA + timedelta(days=20)).isoformat(),
            },
        ]
    }


def test_o_cronograma_marca_o_periodo_e_poe_a_prova_a_confirmar():
    """FR-9651: o período "suspenso", sem "em curso"; o Evento seguinte, "a confirmar"."""
    from processo_seletivo.inscricoes.domain.suspensao import Suspensao
    from processo_seletivo.portal import leitura

    suspensao = Suspensao(AGORA - timedelta(hours=1), 1)
    periodo, prova = leitura.cronograma(_cronograma_com_prova(), AGORA, suspensao=suspensao)
    proximo = leitura.agora_e_proximo(_cronograma_com_prova(), AGORA, suspensao=suspensao)

    assert periodo["situacao"] == SUSPENSO and not periodo["a_confirmar"]
    assert prova["a_confirmar"]
    assert proximo["proximos"][0]["a_confirmar"]


def test_sem_suspensao_nada_fica_a_confirmar():
    from processo_seletivo.portal import leitura

    periodo, prova = leitura.cronograma(_cronograma_com_prova(), AGORA, suspensao=None)

    assert periodo["situacao"] == "em_curso"
    assert not prova["a_confirmar"]
