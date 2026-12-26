"""Qual das convocações de uma pessoa a tela dela e o setor leem (212; FR-3669 da 117)."""

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from processo_seletivo.convocacao.application.selectors import a_que_vale
from processo_seletivo.convocacao.domain import nomes

INICIO = datetime(2027, 1, 1, 9)


def chamada(lista, *registros):
    """`registros`: `(espécie, dia, sem_efeito)`, na ordem em que se sucederam."""
    desfechos, anterior = [], None
    for numero, (especie, dia, sem_efeito) in enumerate(registros):
        desfechos.append(
            SimpleNamespace(
                id=f"{lista}-{numero}",
                desfecho_anterior_id=anterior,
                especie=especie,
                registrado_em=INICIO + timedelta(days=dia),
                sem_efeito=sem_efeito,
            )
        )
        anterior = desfechos[-1].id
    return SimpleNamespace(
        perfil_id="p",
        marco_id="m",
        lista_id=lista,
        desfechos=SimpleNamespace(all=lambda: desfechos),
    )


def fora(dia):
    return (nomes.INDEFERIMENTO, dia, False)


def aceite(dia):
    return (nomes.ACEITE, dia, False)


AUSENTE_REVISTO = (nomes.NAO_ATENDIMENTO, 1, True)


@pytest.mark.parametrize(
    ("mais_nova", "mais_antiga", "vale_a_antiga"),
    [
        (chamada("ampla", fora(2)), chamada("ppi", AUSENTE_REVISTO), True),
        (chamada("ampla", fora(2)), chamada("ppi", AUSENTE_REVISTO, aceite(3)), True),
        (chamada("ampla", fora(2)), chamada("ppi", aceite(0), AUSENTE_REVISTO), True),
        (chamada("ampla", fora(2)), chamada("ppi", fora(1)), False),
        (chamada("ampla"), chamada("ppi", aceite(1)), False),
        (chamada("ampla", aceite(2)), chamada("ppi"), False),
        # O alcance do indeferimento posterior sobre o aceite espera entrega própria (24/12/2026).
        (chamada("ampla", fora(2)), chamada("ppi", aceite(1)), False),
        # Na mesma lista vale a mais recente, sempre (117).
        (chamada("ppi", fora(2)), chamada("ppi", AUSENTE_REVISTO, aceite(3)), False),
    ],
)
def test_entre_duas(mais_nova, mais_antiga, vale_a_antiga):
    assert a_que_vale([mais_nova, mais_antiga]) is (mais_antiga if vale_a_antiga else mais_nova)
