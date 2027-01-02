"""A medida que perdoa o pico não perdoa a regressão (`tests/fixtures/tempo.py`)."""

from itertools import accumulate
from types import SimpleNamespace

import pytest

from tests.fixtures import tempo


@pytest.mark.parametrize(
    "duracoes,menor,medidas",
    [([0.2], 0.2, 1), ([1.6, 0.2], 0.2, 2), ([1.6, 1.4, 1.5], 1.4, 3)],
    ids=["cabe", "pico", "regressao"],
)
def test_so_o_que_estoura_em_todas_as_vezes_fica_acima_do_teto(
    monkeypatch, duracoes, menor, medidas
):
    # Cada medida lê o relógio duas vezes: no começo e no fim.
    leituras = accumulate(passo for durou in duracoes for passo in (0, durou))
    monkeypatch.setattr(tempo, "time", SimpleNamespace(perf_counter=lambda: next(leituras)))
    durou, vezes = tempo.mais_rapida(lambda: None, teto=1)
    assert durou == pytest.approx(menor) and vezes == medidas
