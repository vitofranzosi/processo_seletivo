"""Quem tem as capacidades do comunicado, e quem **não** as tem (192, FR-9410, FR-9411, D-006).

As capacidades são escritas literalmente em `interface/identidade.py`, como todas as do mapa de
papéis, e a concordância com quem as consome precisa de teste: nada no código as liga.
"""

from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.interface.identidade import DESCRICOES, PAPEIS, permissoes_de


def test_a_grafia_e_a_mesma_nos_dois_lugares():
    assert nomes.ELABORAR == "comunicado:elaborar"
    assert nomes.PUBLICAR == "comunicado:publicar"


def test_elaborar_vai_ao_elaborador_e_publicar_ao_publicador():
    assert nomes.ELABORAR in permissoes_de(["elaborador"])
    assert nomes.PUBLICAR in permissoes_de(["publicador"])


def test_nenhum_outro_papel_as_tem():
    """A presidência entra pelo vínculo, objeto a objeto, e não por papel. O Gestor não ganha."""
    com_elaborar = {papel for papel, (_, lista) in PAPEIS.items() if nomes.ELABORAR in lista}
    com_publicar = {papel for papel, (_, lista) in PAPEIS.items() if nomes.PUBLICAR in lista}

    assert com_elaborar == {"elaborador"}
    assert com_publicar == {"publicador"}


def test_o_gestor_nao_elabora_nem_publica_comunicado():
    """`comissao:gerir` é do Gestor e não concede comunicado (D-006): conduzir não é publicar."""
    do_gestor = permissoes_de(["gestor"])

    assert nomes.ELABORAR not in do_gestor
    assert nomes.PUBLICAR not in do_gestor


def test_as_descricoes_dos_dois_papeis_citam_os_comunicados():
    assert "comunicados" in DESCRICOES["elaborador"]
    assert "comunicados" in DESCRICOES["publicador"]
