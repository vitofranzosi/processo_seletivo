"""Quem tem `rascunho:ler`, e só quem tem (112, FR-3502, FR-3522, FR-3523).

A permissão é escrita literalmente em `interface/identidade.py`, como todas as do mapa de papéis. O
conjunto é fechado de propósito: um papel novo não passa a ler o não publicado sem alguém decidir.
"""

from processo_seletivo.interface.identidade import DESCRICOES, PAPEIS
from processo_seletivo.publicacoes.application.leitura_do_nao_publicado import LER
from processo_seletivo.seguranca.acessos import PAPEIS_DE_ACESSO, PAPEIS_INSTITUCIONAIS

QUEM_LE = {"elaborador", "homologador", "publicador", "gestor"}


def test_a_grafia_e_a_mesma_nos_dois_lugares():
    assert LER == "rascunho:ler"


def test_so_os_quatro_papeis_a_tem():
    todos = {**PAPEIS, **PAPEIS_DE_ACESSO, **PAPEIS_INSTITUCIONAIS}

    assert {papel for papel, (_, permissoes) in todos.items() if LER in permissoes} == QUEM_LE


def test_quem_pratica_ato_de_edital_ou_de_retificacao_le_o_que_pratica():
    """Um papel que ganhasse um ato sem a leitura receberia 404 na tela do próprio trabalho."""
    praticam = {
        papel
        for papel, (_, permissoes) in PAPEIS.items()
        if any(p.startswith(("edital:", "retificacao:")) for p in permissoes)
    }

    assert praticam == QUEM_LE


def test_a_capacidade_nao_aparece_como_papel():
    assert LER not in PAPEIS
    assert not any("rascunho" in texto for texto in DESCRICOES.values())
