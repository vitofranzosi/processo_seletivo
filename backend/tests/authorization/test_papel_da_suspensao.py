"""Quem tem a capacidade de suspender e retomar as inscrições, e quem **não** a tem (194, FR-9680).

A capacidade é escrita literalmente em `interface/identidade.py`, como todas as do mapa de papéis, e
a concordância com quem a consome precisa de teste: nada no código as liga. `QE-1` da 194: só o
Gestor, e ela não é a de cancelar.
"""

from processo_seletivo.inscricoes.domain.suspensao import SUSPENDER
from processo_seletivo.interface.identidade import DESCRICOES, PAPEIS, permissoes_de


def test_a_grafia_e_a_mesma_nos_dois_lugares():
    assert SUSPENDER == "inscricoes:suspender"


def test_so_o_gestor_a_tem():
    com_a_capacidade = {papel for papel, (_, lista) in PAPEIS.items() if SUSPENDER in lista}

    assert com_a_capacidade == {"gestor"}
    assert SUSPENDER in permissoes_de(["gestor"])


def test_ela_nao_e_a_de_cancelar():
    """Uma é reversível, a outra não: nenhum papel ganha uma pela outra."""
    assert SUSPENDER != "edital:cancelar"
    assert "edital:cancelar" not in permissoes_de(["elaborador", "publicador", "homologador"])


def test_a_descricao_do_gestor_cita_a_suspensao():
    assert "suspende e retoma as inscrições" in DESCRICOES["gestor"]
