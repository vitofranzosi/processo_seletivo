"""Quanto falta para o vencimento, e o que é curto (215, FR-11925, SC-5704)."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from processo_seletivo.convocacao.domain.prazo_apresentado import curto, tempo_ate

AGORA = datetime(2026, 12, 23, 10, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))


@pytest.mark.parametrize(
    ("falta", "texto", "e_curto"),
    [
        (timedelta(seconds=30), "menos de 1 minuto", True),
        (timedelta(minutes=1), "1 minuto", True),
        (timedelta(minutes=40), "40 minutos", True),
        (timedelta(hours=1, minutes=59), "1 hora", True),
        (timedelta(hours=24), "1 dia", True),
        (timedelta(hours=27), "1 dia e 3 horas", True),
        (timedelta(hours=47, minutes=59), "1 dia e 23 horas", True),
        (timedelta(hours=48), "2 dias", False),
        (timedelta(days=7) - timedelta(minutes=1), "7 dias", False),
        (timedelta(days=7), "7 dias", False),
    ],
)
def test_o_tempo_e_a_regua_das_48_horas(falta, texto, e_curto):
    assert (tempo_ate(AGORA + falta, AGORA), curto(AGORA + falta, AGORA)) == (texto, e_curto)


def test_vencido_nao_tem_tempo_nem_e_curto():
    assert tempo_ate(AGORA, AGORA) == "" and curto(AGORA - timedelta(hours=1), AGORA) is False
