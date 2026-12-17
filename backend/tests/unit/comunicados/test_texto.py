"""O texto do comunicado: blocos, endereços e limites (192, FR-9418, FR-9419, FR-9421, FR-9454)."""

import pytest

from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.comunicados.domain.texto import (
    Item,
    Paragrafo,
    blocos,
    enderecos,
    problemas,
    segmentos,
)


def test_linha_em_branco_separa_paragrafos_e_a_quebra_simples_junta():
    texto = "Primeira linha\ncontinua aqui.\n\n  Segundo parágrafo.  \n\n\n\nTerceiro."

    assert blocos(texto) == (
        Paragrafo("Primeira linha continua aqui."),
        Paragrafo("Segundo parágrafo."),
        Paragrafo("Terceiro."),
    )


@pytest.mark.parametrize("marcador", ["•", "-"])
def test_linha_com_marcador_e_espaco_vira_item(marcador):
    texto = f"Antes:\n{marcador} um\n{marcador} dois\ncontinua o dois\n\nDepois."

    assert blocos(texto) == (
        Paragrafo("Antes:"),
        Item("um"),
        Item("dois continua o dois"),
        Paragrafo("Depois."),
    )


def test_hifen_sem_espaco_nao_e_item():
    assert blocos("-5 graus") == (Paragrafo("-5 graus"),)


def test_marcacao_escrita_sai_como_texto():
    texto = "<b>negrito</b> **forte** <script>alert(1)</script>"

    assert blocos(texto) == (Paragrafo(texto),)
    assert all(href == "" for _, href in segmentos(texto))


def test_enderecos_da_web_e_de_email():
    texto = "Veja https://www.youtube.com/@cefor. Dúvidas: coordenacao@cefor.ifes.edu.br"

    assert enderecos(texto) == ["https://www.youtube.com/@cefor", "coordenacao@cefor.ifes.edu.br"]
    links = [href for _, href in segmentos(texto) if href]
    assert links == ["https://www.youtube.com/@cefor", "mailto:coordenacao@cefor.ifes.edu.br"]


def test_o_texto_dos_segmentos_reconstitui_o_original():
    texto = "a https://x.org/p?q=1 b c@d.br e"

    assert "".join(pedaco for pedaco, _ in segmentos(texto)) == texto


@pytest.mark.parametrize(
    "texto",
    ["javascript:alert(1)", "ftp://exemplo.org/arquivo", "data:text/html,oi", "www.exemplo.org"],
)
def test_outro_esquema_nao_e_endereco(texto):
    assert enderecos(texto) == []


def test_titulo_e_texto_validos_nao_tem_problema():
    assert problemas("Aula inaugural", "Será no dia 03/09/2026.") == []


@pytest.mark.parametrize(
    ("titulo", "texto", "codigo"),
    [
        ("", "texto", nomes.TITULO_INVALIDO),
        ("ab", "texto", nomes.TITULO_INVALIDO),
        ("   ", "texto", nomes.TITULO_INVALIDO),
        ("a" * 151, "texto", nomes.TITULO_INVALIDO),
        ("Duas\nlinhas", "texto", nomes.TITULO_INVALIDO),
        ("Título", "", nomes.TEXTO_INVALIDO),
        ("Título", "   \n  ", nomes.TEXTO_INVALIDO),
        ("Título", "a" * 6001, nomes.TEXTO_INVALIDO),
    ],
)
def test_limites_e_vazio(titulo, texto, codigo):
    assert codigo in {problema.codigo for problema in problemas(titulo, texto)}


def test_os_limites_valem_sem_os_espacos_das_pontas():
    assert problemas("Título", "  " + "a" * 6000 + "\n\n ") == []
    assert problemas("a" * 150, "texto") == []


def test_motivo_fora_de_dez_a_mil_caracteres():
    assert {p.codigo for p in problemas("Título", "texto", "curto")} == {nomes.MOTIVO_INVALIDO}
    assert problemas("Título", "texto", "um motivo suficiente") == []
    assert {p.codigo for p in problemas("Título", "texto", "a" * 1001)} == {nomes.MOTIVO_INVALIDO}


def test_caractere_sem_grafia_e_apontado_com_o_campo_e_a_linha():
    achados = problemas("Nota ≥ 7", "linha um\nlinha dois ≥ três")

    sem_grafia = [p for p in achados if p.codigo == nomes.CARACTERE_SEM_GRAFIA]
    assert [(p.campo, p.linha) for p in sem_grafia] == [("titulo", 1), ("texto", 2)]
    assert "≥" in sem_grafia[0].mensagem
    assert "U+2265" in sem_grafia[0].mensagem


def test_o_marcador_colado_do_word_vira_item_e_nao_e_problema():
    """O `●` normaliza para `•` (grafia): é item, e não caractere sem grafia."""
    assert problemas("Título", "● item colado") == []
    assert blocos("● item colado") == (Item("item colado"),)
