"""O app `ia` não conhece quem o usa (252, FR-15600)."""

from tests.test_diagnostico_e_ponta import importados, modulos

CONSUMIDORES = ("duvidas", "interface", "portal", "editais", "inscricoes", "diagnostico")


def test_o_servico_de_ia_nao_importa_nenhum_consumidor():
    culpados = {
        str(caminho): nome
        for caminho in modulos("ia")
        for nome in importados(caminho)
        for app in CONSUMIDORES
        if nome.startswith(f"processo_seletivo.{app}")
    }
    assert culpados == {}
