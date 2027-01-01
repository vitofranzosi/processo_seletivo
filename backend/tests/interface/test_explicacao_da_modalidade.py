"""A elaboração oferece a explicação que o candidato lê, e a Revisão diz qual falta (276)."""

from processo_seletivo.editais.domain.alcance import explicacao_da_modalidade
from processo_seletivo.interface import revisao
from tests.fixtures.selecao import rascunho_de_selecao


def test_a_descricao_que_repete_o_nome_nao_e_explicacao():
    assert explicacao_da_modalidade({"name": "PcD", "description": " PcD "}) == ""
    assert explicacao_da_modalidade({"name": "PcD"}) == ""
    assert explicacao_da_modalidade({"name": "PcD", "description": "Com laudo."}) == "Com laudo."


def test_a_elaboracao_oferece_a_explicacao_e_a_revisao_diz_qual_falta():
    """Só a reserva: a ampla se explica sozinha."""
    docente = rascunho_de_selecao()["profiles"][0]

    def modalidades():
        linhas = revisao._perfil(docente, {"profiles": [docente], "stages": []})["linhas"]
        return [str(linha) for linha in linhas if str(linha).startswith("Modalidade: ")]

    ampla, reserva = modalidades()
    assert "sem explicação" not in ampla
    assert "sem explicação para o candidato" in reserva
    docente["competitionModalities"][1]["description"] = "Para quem se autodeclara."
    _, reserva = modalidades()
    assert "Para quem se autodeclara." in reserva and "sem explicação" not in reserva
