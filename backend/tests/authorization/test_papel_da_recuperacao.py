"""Quem pede e quem aprova a recuperação de acesso (237, FR-13920).

As permissões estão escritas em dois lugares — a fronteira de identidade não importa quem as consome
—, e é aqui que a grafia se confere.
"""

from processo_seletivo.identidade.application import recuperacao
from processo_seletivo.interface.identidade import PAPEIS
from processo_seletivo.seguranca.acessos import PAPEIS_DE_ACESSO, PAPEIS_INSTITUCIONAIS


def com(permissao):
    todos = {**PAPEIS, **PAPEIS_DE_ACESSO, **PAPEIS_INSTITUCIONAIS}
    return {papel for papel, (_, lista) in todos.items() if permissao in lista}


def test_o_apoio_e_o_gestor_pedem_e_so_o_gestor_aprova():
    assert com(recuperacao.PEDIR) == {"apoio", "gestor"}
    assert com(recuperacao.APROVAR) == {"gestor"}
