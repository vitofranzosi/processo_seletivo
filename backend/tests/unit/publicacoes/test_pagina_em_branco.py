"""O título seguido de um bloco quase do tamanho da página não deixa página em branco.

O bloco cabia numa página inteira, mas não no espaço abaixo do título, e a paginação saltava. A
quebra leva o título junto, e então a página de onde ele saiu ficava vazia e na seguinte faltava o
mesmo espaço. Apareceu em 22/12/2026, numa conferência com composições aleatórias.
"""

import pytest

from processo_seletivo.publicacoes.infrastructure.pdf import (
    DESTAQUE,
    INTEIRO,
    NEGRITO,
    RODAPE,
    Composicao,
)

LINHAS_DO_BLOCO = 48


def _titulo(composicao, texto="TITULO"):
    composicao.escrever(texto, tamanho=11, fonte=NEGRITO, antes=20, junto=True)


def _corpo(composicao, linhas=LINHAS_DO_BLOCO):
    for numero in range(linhas):
        composicao.escrever(f"linha {numero}", tamanho=10)


def _textos(paginas):
    return [[linha[0] for linha in linhas] for linhas, _ in paginas]


@pytest.mark.parametrize("coeso", [True, INTEIRO], ids=["coeso", "inteiro"])
@pytest.mark.parametrize("moldura", [False, True, DESTAQUE], ids=["sem", "moldura", "destaque"])
@pytest.mark.parametrize("equilibrio", [False, True], ids=["cascata", "equilibrio"])
@pytest.mark.parametrize("antes", [0, 48], ids=["no alto", "no meio"])
def test_o_bloco_que_nao_cabe_abaixo_do_titulo_comeca_ali_mesmo(antes, equilibrio, moldura, coeso):
    composicao = Composicao(equilibrio=equilibrio)
    for _ in range(antes):
        composicao.escrever("x", tamanho=10)
    _titulo(composicao)
    with composicao.bloco(moldura=moldura, coeso=coeso):
        _corpo(composicao)
    paginas = composicao.paginar()

    textos = _textos(paginas)
    assert all(textos), f"página em branco: {[len(pagina) for pagina in textos]}"
    if antes:
        assert set(textos.pop(0)) == {"x"}
    assert textos[0][:2] == ["TITULO", "linha 0"]
    assert [t for pagina in textos for t in pagina[pagina is textos[0] :]] == [
        f"linha {numero}" for numero in range(LINHAS_DO_BLOCO)
    ]
    assert len(textos) == 2
    assert min(linha[4] for linhas, _ in paginas for linha in linhas) >= RODAPE + 24
    # A moldura partida fecha numa página e reabre na seguinte; nenhuma sai em volta de nada.
    esperados = 1 if moldura else 0
    assert [len(tracos) for _, tracos in paginas[-2:]] == [esperados, esperados]


def test_o_bloco_dentro_do_bloco_tambem_nao_salta_so_com_o_titulo():
    """A mesma falta de espaço, um degrau abaixo na cascata."""
    composicao = Composicao()
    _titulo(composicao)
    with composicao.bloco():
        _titulo(composicao, "SUBTITULO")
        with composicao.bloco(moldura=True):
            _corpo(composicao)
    paginas = _textos(composicao.paginar())
    assert all(paginas)
    assert paginas[0][:3] == ["TITULO", "SUBTITULO", "linha 0"]


def test_o_salto_que_deixa_linhas_para_tras_continua_valendo():
    """A quebra leva até um terço de página de títulos: acima disso, a página não fica vazia.

    E, na seguinte, o bloco cabe inteiro. Saltar ainda é a melhor saída.
    """
    composicao = Composicao()
    for numero in range(20):
        composicao.escrever(f"rótulo {numero}", tamanho=11, fonte=NEGRITO, junto=True)
    with composicao.bloco():
        _corpo(composicao, 32)
    primeira, segunda = _textos(composicao.paginar())
    assert primeira and all(texto.startswith("rótulo") for texto in primeira)
    assert segunda[-32:] == [f"linha {numero}" for numero in range(32)]
