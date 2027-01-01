"""O protocolo que o candidato leva embora (US5 da 009, FR-062)."""

import re
from datetime import UTC, datetime

import pytest

from processo_seletivo.inscricoes.domain.protocolo import ALFABETO, COMPRIMENTO, gerar
from processo_seletivo.recursos.domain.protocolo import gerar as gerar_do_recurso

FORMA = re.compile(r"^INS-(\d{4})-([" + ALFABETO + r"]{" + str(COMPRIMENTO) + r"})$")

EM_2026 = datetime(2026, 9, 1, 12, tzinfo=UTC)


def test_a_forma_e_a_declarada():
    assert FORMA.match(gerar(EM_2026))


@pytest.mark.parametrize(
    ("instante", "ano"),
    [
        # 20h59 e 21h de 31/12/2026 em Brasília: em UTC, o ano vira entre os dois.
        (datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC), 2026),
        (datetime(2027, 1, 1, 0, 0, 0, tzinfo=UTC), 2026),
        # 21h30, e o último segundo do ano em Brasília.
        (datetime(2027, 1, 1, 0, 30, 0, tzinfo=UTC), 2026),
        (datetime(2027, 1, 1, 2, 59, 59, tzinfo=UTC), 2026),
        # A meia-noite de Brasília.
        (datetime(2027, 1, 1, 3, 0, 0, tzinfo=UTC), 2027),
    ],
)
def test_o_ano_e_o_do_ato_no_horario_de_brasilia(instante, ano):
    assert gerar(instante).startswith(f"INS-{ano}-")
    assert gerar_do_recurso(instante).startswith(f"REC-{ano}-")


@pytest.mark.parametrize("ambiguo", ["0", "O", "1", "I", "L"])
def test_o_alfabeto_nao_tem_caractere_que_se_confunde(ambiguo):
    """Ele é ditado ao telefone, copiado à mão e lido em voz alta."""
    assert ambiguo not in ALFABETO


def test_nao_e_sequencial():
    """Sequência diria quantas inscrições existem e em que ordem chegaram."""
    sorteios = {gerar(EM_2026) for _ in range(200)}

    assert len(sorteios) > 190, "duzentos sorteios não podem colidir em massa"


def test_o_espaco_de_sorteio_e_grande_o_bastante_para_a_escala_prevista():
    """Milhares de inscrições por seleção contra 31^8 combinações."""
    assert len(ALFABETO) ** COMPRIMENTO > 10**11
