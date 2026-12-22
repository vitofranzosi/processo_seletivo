"""Três defeitos da tabela do documento, que só se viam na página renderizada.

Dois o estudo de esforço mediu no papel (§12, itens 7 e 14), no Cronograma do 78/2026 e do 140/2025
publicados. O terceiro — o cabeçalho de duas linhas que a continuação repetia numa altura só — veio
da validação visual da publicação de convocados, em 22/12/2026. Nos três, o `pdftotext` lia o texto
certo.
"""

from processo_seletivo.publicacoes.infrastructure.pdf import (
    CORPO_TABELA,
    FOLGA_DA_CELULA,
    LARGURA,
    MARGEM,
    METRICA_DO_EDITAL,
    NEGRITO,
    PADDING_DA_COLUNA,
    REGULAR,
    RODAPE,
    TOPO,
    Composicao,
    _larguras_das_colunas,
    _tabela,
    largura,
)

CABECALHO = ["Nº", "Evento", "Início", "Término", "Onde"]


def _evento(numero, descricao, onde="—"):
    return [str(numero), descricao, "05/08/2026, às 00h", "11/09/2026, às 23h59", onde]


def _naturais(linhas):
    """O que cada coluna pede, sem teto — a medida que `_larguras_das_colunas` parte."""
    return [
        max(
            largura(CABECALHO[c], CORPO_TABELA, NEGRITO),
            *(largura(linha[c], CORPO_TABELA, REGULAR) for linha in linhas),
        )
        + PADDING_DA_COLUNA
        for c in range(len(CABECALHO))
    ]


def test_duas_colunas_longas_nao_espremem_as_curtas():
    """Com Evento **e** Onde longos, "Nº" saía cortado e cada data ocupava três linhas.

    O excesso era tirado da mais larga até ela não caber no piso — e então todas encolhiam na
    mesma proporção, inclusive o número e as datas, que eram as que cabiam.
    """
    linhas = [
        _evento(
            1, "Realização do Sorteio das vagas — transmissão no canal do Ifes/Cefor no YouTube"
        ),
        _evento(
            2,
            "Classificação Preliminar (resultado do sorteio)",
            "Salão de Reuniões, terceiro piso, prédio do Cefor; transmissão pelo YouTube",
        ),
        _evento(10, "Publicação do Resultado Final e homologação das matrículas"),
    ]
    disponivel = LARGURA - 2 * MARGEM
    naturais = _naturais(linhas)

    colunas = _larguras_das_colunas(CABECALHO, linhas, CORPO_TABELA, disponivel)

    assert abs(sum(colunas) - disponivel) < 0.01, "a tabela ocupa a área útil, nem mais nem menos"
    for indice in (0, 2, 3):
        assert colunas[indice] >= naturais[indice] - 0.01, (
            f"a coluna {CABECALHO[indice]!r} foi espremida abaixo do que o conteúdo dela pede"
        )


def test_uma_coluna_longa_continua_cedendo_sozinha():
    """O caso que a regra anterior já resolvia: quem estoura a linha é quem cede."""
    linhas = [_evento(1, "D" * 400)]
    disponivel = LARGURA - 2 * MARGEM
    naturais = _naturais(linhas)

    colunas = _larguras_das_colunas(CABECALHO, linhas, CORPO_TABELA, disponivel)

    assert colunas[1] < naturais[1]
    for indice in (0, 2, 3, 4):
        assert colunas[indice] >= naturais[indice] - 0.01


def _fios_horizontais(fios):
    return [fio for fio in fios if fio[0] == "seg" and fio[2] == fio[4]]


def test_a_linha_que_abre_a_pagina_seguinte_ganha_o_seu_fio():
    """No 78/2026 as linhas 7 e 8 saíam fundidas; no 140/2025, as 6 e 7.

    O estudo leu nisso "células iguais", e não era: nos dois casos a primeira das duas é a linha
    que a quebra levou para a página seguinte. O início dela era anotado antes da quebra, e a
    quebra recomeçava o quadro sem ele — a linha não entrava na grade, e o fio abaixo dela sumia.
    """
    composicao = Composicao()
    # Texto bastante para que a tabela comece perto do pé da página e se parta.
    for _ in range(40):
        composicao.escrever("Parágrafo de enchimento.", tamanho=10)
    linhas = [
        _evento(n, f"Evento de número {n}, com descrição em duas linhas " * 2) for n in range(1, 13)
    ]
    _tabela(composicao, CABECALHO, linhas, recuo=0.0)

    paginas = composicao.paginar()
    com_tabela = [(textos, fios) for textos, fios in paginas if any(t[0] == "Nº" for t in textos)]
    assert len(com_tabela) >= 2, "o cenário precisa partir a tabela entre páginas"

    for textos, fios in com_tabela:
        numeros = [t[0] for t in textos if t[0].isdigit()]
        # Cabeçalho + as linhas da página: um fio abaixo de cada uma, menos a última, que fecha
        # no contorno.
        assert len(_fios_horizontais(fios)) == len(numeros), (
            f"linhas {numeros}: {len(_fios_horizontais(fios))} fios"
        )


def _paginas_da_relacao(colunas, pessoas=20):
    """A relação informativa de convocados, com as colunas pedidas."""
    celulas = {
        "Nome": "MARIA APARECIDA DE SOUZA {n:02d}",
        "Protocolo": "INS-2026-K7M4Q2{n:02d}",
        "Prazo": "até 20/11/2026, às 23h59",
        "Convocação oficial": "publicada em página pública da seleção no GPS, 16/11/2026 às 10h00",
        "Observação": "corrige a convocação divulgada na 1ª publicação de convocados",
    }
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    linhas = [[celulas[coluna].format(n=n) for coluna in colunas] for n in range(pessoas)]
    _tabela(composicao, colunas, linhas, recuo=0.0)
    paginas = composicao.paginar()
    assert len(paginas) >= 2, "o cenário precisa partir a tabela entre páginas"
    return paginas


def _cabecalho_e_corpo(textos):
    return [t for t in textos if t[1] == NEGRITO], [t for t in textos if t[1] == REGULAR]


def test_o_cabecalho_repetido_de_duas_linhas_nao_se_sobrepoe():
    """Na segunda página, "Convocação" e "oficial" saíam uma sobre a outra.

    A repetição guardava de cada célula só o texto e a posição horizontal, e desenhava todas numa
    altura só. O cabeçalho da continuação é o mesmo da primeira página: as linhas guardam entre si a
    distância que tinham lá, e o quadro as cobre inteiras.
    """
    paginas = _paginas_da_relacao(
        ["Nome", "Protocolo", "Prazo", "Convocação oficial", "Observação"]
    )
    original, _ = _cabecalho_e_corpo(paginas[0][0])
    distancias = [(t[0], t[3], round(original[0][4] - t[4], 6)) for t in original]
    assert {d[2] > 0 for d in distancias} == {False, True}, "o cabeçalho precisa quebrar em duas"

    for textos, fios in paginas[1:]:
        repetido, corpo = _cabecalho_e_corpo(textos)
        assert [(t[0], t[3], round(repetido[0][4] - t[4], 6)) for t in repetido] == distancias

        ultima_linha = min(t[4] for t in repetido)
        [(_, _, base, _, altura)] = [fio for fio in fios if fio[0] == "fundo"]
        assert base == ultima_linha - FOLGA_DA_CELULA - 3, "o sombreado cobre as duas linhas"
        assert base + altura == TOPO + FOLGA_DA_CELULA
        assert base in [fio[2] for fio in _fios_horizontais(fios)], "o fio fecha o cabeçalho"

        # A altura das duas linhas entra na conta da página: a primeira pessoa começa abaixo do
        # cabeçalho, e a última não invade o rodapé.
        assert max(t[4] for t in corpo) <= ultima_linha - CORPO_TABELA * 1.45
        assert min(t[4] for t in corpo) >= RODAPE + 24


def test_o_cabecalho_repetido_de_uma_linha_continua_na_mesma_altura():
    """O caso comum não muda: um documento já composto assim sai com os mesmos bytes."""
    for textos, fios in _paginas_da_relacao(["Nome", "Protocolo", "Prazo"], pessoas=60)[1:]:
        repetido, _ = _cabecalho_e_corpo(textos)
        altura_da_linha = TOPO - CORPO_TABELA * 1.45
        assert [(t[0], t[4]) for t in repetido] == [
            (coluna, altura_da_linha) for coluna in ("Nome", "Protocolo", "Prazo")
        ]
        [sombreado] = [fio for fio in fios if fio[0] == "fundo"]
        assert sombreado[2] == altura_da_linha - FOLGA_DA_CELULA - 3
