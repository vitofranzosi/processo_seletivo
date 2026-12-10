"""A sequência na lista do que não se corrige depois de publicado (184, achado do navegador).

A Revisão mostrava o valor cru — `[None, '0000…832', None, '0000…831']` e `RESTART` — a quem
confere, porque `_valor_definitivo` não conhecia os dois caminhos novos.
"""

from processo_seletivo.interface.revisao import _valor_definitivo

PCD = "00000000-0000-4000-8000-000000000832"
PPI = "00000000-0000-4000-8000-000000000831"
SNAPSHOT = {
    "profiles": [
        {
            "competitionModalities": [
                {"id": PCD, "code": "PCD", "name": "Pessoas com deficiência"},
                {"id": PPI, "code": "PPI", "name": "Pretos, pardos e indígenas"},
            ]
        }
    ]
}


def test_as_posicoes_saem_por_extenso():
    valor = _valor_definitivo(
        "profiles", "convocationSequence/positions", [None, PCD, None, PPI], SNAPSHOT
    )

    assert valor == (
        "1ª ampla concorrência; 2ª Pessoas com deficiência; 3ª ampla concorrência; "
        "4ª Pretos, pardos e indígenas"
    )


def test_o_codigo_que_o_quadro_nao_tem_sai_como_foi_escrito():
    valor = _valor_definitivo("profiles", "convocationSequence/positions", ["PPIQ"], SNAPSHOT)

    assert valor == "1ª PPIQ"


def test_a_regra_de_fim_sai_em_palavras():
    assert (
        _valor_definitivo("profiles", "convocationSequence/endRule", "RESTART", SNAPSHOT)
        == "recomeça da primeira"
    )
    assert _valor_definitivo("profiles", "convocationSequence/endRule", "END", SNAPSHOT) == (
        "encerra"
    )
