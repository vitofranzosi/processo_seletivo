"""O instante do sorteio entre o campo de data e hora e o conteúdo (202, FR-10502, FR-10504).

O campo manda `AAAA-MM-DDTHH:MM`, sem fuso; o conteúdo guarda RFC 3339 com fuso. A conversão é
uma só, e serve à gravação e à conferência na Caixa (R-001). Testada sem banco: é aritmética de
relógio, e é nela que um deslocamento errado mudaria o dia da extração.
"""

import pytest

from processo_seletivo.interface.forms import instante_do_sorteio, instante_no_campo


def test_vazio_continua_vazio():
    assert instante_do_sorteio("") == ""
    assert instante_do_sorteio("   ", "2026-11-20T20:00:00-03:00") == ""


def test_o_digitado_ganha_o_fuso_institucional():
    assert instante_do_sorteio("2026-11-20T20:00") == "2026-11-20T20:00:00-03:00"


def test_o_fuso_vem_da_zona_naquela_data_e_nao_de_um_deslocamento_fixo():
    """Em 2018 o horário de verão valia em São Paulo: a zona dá `-02:00` a 20/11/2018."""
    assert instante_do_sorteio("2018-11-20T20:00") == "2018-11-20T20:00:00-02:00"


def test_o_que_ja_traz_o_deslocamento_passa_como_veio():
    """É o que a importação, o assistente e as fixtures enviam: nada a converter."""
    assert instante_do_sorteio("2026-11-20T21:00:00-02:00") == "2026-11-20T21:00:00-02:00"


def test_o_ilegivel_passa_como_veio_para_a_validacao_de_dominio_recusar():
    assert instante_do_sorteio("amanhã à noite") == "amanhã à noite"


@pytest.mark.parametrize(
    "gravado",
    ["2026-11-20T20:00:00-03:00", "2026-11-20T21:00:00-02:00", "2026-11-20T20:00:30-03:00"],
)
def test_o_mesmo_minuto_preserva_o_gravado(gravado):
    """202, D-001: gravar sem tocar no campo não reescreve deslocamento nem apaga segundos."""
    assert instante_do_sorteio("2026-11-20T20:00", gravado) == gravado


def test_outro_minuto_e_o_digitado_no_fuso_institucional():
    assert (
        instante_do_sorteio("2026-11-20T20:01", "2026-11-20T20:00:30-03:00")
        == "2026-11-20T20:01:00-03:00"
    )


def test_gravado_ilegivel_nao_e_preservado():
    assert instante_do_sorteio("2026-11-20T20:00", "lixo") == "2026-11-20T20:00:00-03:00"


@pytest.mark.parametrize(
    ("gravado", "no_campo"),
    [
        ("2026-11-20T20:00:00-03:00", "2026-11-20T20:00"),
        ("2026-11-20T21:00:00-02:00", "2026-11-20T20:00"),
        ("2026-11-20T20:00:30-03:00", "2026-11-20T20:00"),
        ("", ""),
        ("lixo", ""),
        ("2026-11-20T20:00", ""),
    ],
)
def test_o_campo_mostra_o_gravado_ao_minuto_no_fuso_institucional(gravado, no_campo):
    """Sem segundos: com eles, o `step` padrão do campo impediria o envio do formulário (R-004).

    O instante sem fuso não é mostrado: a validação o recusaria, e escolher um fuso para ele aqui
    seria decidir no lugar de quem o escreveu.
    """
    assert instante_no_campo(gravado) == no_campo
