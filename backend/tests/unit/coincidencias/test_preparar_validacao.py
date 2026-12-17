from datetime import datetime

import pytest
from django.core.management.base import CommandError

from processo_seletivo.coincidencias.management.commands import (
    preparar_validacao_cpf_coincidente as preparacao,
)
from processo_seletivo.shared.tempo import ZONA


def test_a_rodada_preserva_o_codigo_original_e_distingue_as_seguintes():
    assert preparacao._codigo_da_rodada(1) == "PS-CPF-182-2026"
    assert preparacao._codigo_da_rodada(2) == "PS-CPF-182-2026-R2"
    assert preparacao._codigo_da_rodada(7) == "PS-CPF-182-2026-R7"


def test_cada_rodada_reserva_outro_par_de_numeros_de_edital():
    assert preparacao._numeros_da_rodada(1) == ("82", "83")
    assert preparacao._numeros_da_rodada(2) == ("84", "85")
    assert preparacao._numeros_da_rodada(9) == ("98", "99")


def test_o_cronograma_pode_manter_as_inscricoes_abertas_por_varios_dias(monkeypatch):
    agora = datetime(2026, 12, 1, 9, tzinfo=ZONA)
    monkeypatch.setattr(preparacao.timezone, "now", lambda: agora)

    cronograma = preparacao._cronograma(
        preparacao.NUMERO_A,
        sorteio=True,
        dias_inscricoes=7,
    )

    assert cronograma[0]["endAt"] == datetime(2026, 12, 8, 23, 59, tzinfo=ZONA)
    assert cronograma[1]["startAt"] == datetime(2026, 12, 12, 9, tzinfo=ZONA)
    # Sem os eventos de evidência e de revisão desde a `193` (FR-9572): o envio vai até o fim
    # das inscrições, e a revisão não tem prazo próprio.
    assert len(cronograma) == 3
    assert not any("evid" in item["description"].lower() for item in cronograma)


@pytest.mark.parametrize(
    ("opcoes", "mensagem"),
    [
        ({"rodada": 0, "dias_inscricoes": 7}, "rodada"),
        ({"rodada": 10, "dias_inscricoes": 7}, "rodada"),
        ({"rodada": 2, "dias_inscricoes": 31}, "dias de inscrições"),
    ],
)
def test_parametros_que_criariam_uma_rodada_invalida_sao_recusados(opcoes, mensagem):
    with pytest.raises(CommandError, match=mensagem):
        preparacao.Command().handle(**opcoes)
