"""As recusas do instante da ocorrência falam o rótulo da tela (202, FR-10509, SC-4304).

Elas citavam `occurrenceAt` e "RFC 3339 com fuso — como 2026-11-20T20:00:00-03:00": o
identificador técnico e um padrão, para quem compõe o Edital pela tela. O que a validação aceita
não muda (FR-10510) — só o que ela diz.
"""

import copy
import re

import pytest

from processo_seletivo.editais.domain.perfis import (
    ProfileValidationError,
    validate_common_draw_method,
)
from tests.fixtures.sorteio import METODO

ROTULO = "«Quando a ocorrência acontece»"
DESLOCAMENTO = re.compile(r"[+-]\d{2}:\d{2}")


def _recusa(**campos):
    metodo = copy.deepcopy(METODO)
    metodo.update(campos)
    with pytest.raises(ProfileValidationError) as recusa:
        validate_common_draw_method(metodo)
    return str(recusa.value)


@pytest.mark.parametrize(
    "instante",
    [
        "",  # ausente, com o concurso declarado
        "amanhã à noite",  # ilegível
        "2026-11-20T20:00:00",  # sem fuso
    ],
)
def test_a_recusa_nomeia_o_campo_e_nao_o_identificador_nem_o_formato(instante):
    frase = _recusa(occurrenceAt=instante)

    assert ROTULO in frase
    assert "occurrenceAt" not in frase
    assert "RFC 3339" not in frase
    assert not DESLOCAMENTO.search(frase), frase


def test_a_ausencia_diz_o_que_fazer_e_mantem_a_descricao_dos_campos():
    frase = _recusa(occurrenceAt="")

    assert "o instante publicado em que a ocorrência acontece" in frase
    assert "informe a data e a hora da extração ou escolha o Evento do Cronograma" in frase


def test_o_ilegivel_diz_o_que_fazer():
    assert "informe a data e a hora da extração" in _recusa(occurrenceAt="amanhã à noite")


def test_o_que_a_validacao_aceita_nao_muda():
    metodo = copy.deepcopy(METODO)
    metodo["occurrenceAt"] = "2026-11-20T21:00:00-02:00"

    validate_common_draw_method(metodo)
