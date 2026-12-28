"""A carta da convocação (231): o texto, a leitura dele de volta e o que ela nunca afirma."""

import re
from html import unescape
from pathlib import Path

import pytest

from processo_seletivo.avisos.domain import convocacao as texto
from processo_seletivo.avisos.domain.convocacao import Carta, primeiro_nome
from processo_seletivo.shared import correio
from tests.unit.avisos.test_texto_da_convocacao import LINK, NADA, compor

RAIZ = Path(__file__).resolve().parents[3] / "processo_seletivo"
ASSINA = ("Helena Prado", "Diretora-Geral")
PRIMEIRA = Carta(primeiro_nome="Ana", assina=ASSINA)
SEGUINTE = Carta(seguinte=True, primeiro_nome="Ana", assina=ASSINA, requerimento=True)
CARTAS = {
    "primeira": {"carta": PRIMEIRA},
    "seguinte": {"carta": SEGUINTE},
    "nada-a-fazer": {"carta": PRIMEIRA, "passo": NADA},
    "sem-nome-nem-vaga": {"carta": Carta(), "curso": "", "prazo": None, "atendimento": ""},
}

#: O que a convocação não decide, o elogio que não vale para sorteio e o gênero (FR-13305).
PROIBIDOS = (
    r"aprovad|matriculad|contratad|admitid|selecionad|classificad|convocad[oa]s?\(|bem-vind"
    r"|garantid|direito|a vaga é sua|sua vaga é|merec|desempenho|destac|conquist|prezad|querid"
)


def lido(html):
    sem_links = re.sub(r"</?a\b[^>]*>", "", html)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", sem_links)))


def test_a_ordem_da_carta():
    """FR-13301: a notícia, o passo, o prazo, o link, a ressalva e quem assina."""
    assunto, corpo = compor(carta=PRIMEIRA)
    assert assunto == compor()[0], "o assunto não muda (FR-13306)"
    partes = [
        "Ana,\n\nParabéns!",
        "É com alegria que o Ifes chama você para uma vaga do Edital 01/2026:",
        "Pós em Informática\nProcesso Seletivo 2026",
        "chegou até aqui.",
        "Seu próximo passo: Enviar documentos.",
        "Prazo para atender: até segunda-feira, 28/12/2026, às 17h00.",
        LINK,
        "ainda não é o resultado",
        "Mais uma vez, parabéns.",
        "Helena Prado\nDiretora-Geral",
        "código de seis dígitos",
        "Este aviso não a substitui.",
        "O caminho até a sua vaga.\nCefor/Ifes — Seleções",
    ]
    assert [corpo.index(p) for p in partes] == sorted(corpo.index(p) for p in partes)


def test_a_chamada_seguinte_e_a_matricula():
    _, corpo = compor(carta=SEGUINTE)
    assert "Chegou a sua vez!" in corpo and "Uma vaga ficou livre no Edital 01/2026" in corpo
    assert "ainda não é a matrícula" in corpo and "ainda não é o resultado" not in corpo


def test_nada_a_fazer_nao_fala_de_prazo():
    assunto, corpo = compor(**CARTAS["nada-a-fazer"])
    assert "prazo" not in (assunto + corpo).lower()


def test_a_correcao_vence_a_carta():
    """FR-13300: corrigir precisa dizer o que mudou, e não celebrar de novo."""
    _, corpo = compor(carta=PRIMEIRA, correcao=texto.Correcao("A mensagem de ontem"))
    assert "foi corrigida" in corpo and "Parabéns" not in corpo


def test_sem_publicacao_assina_a_unidade():
    """FR-13303."""
    _, corpo = compor(carta=Carta(primeiro_nome="Ana"))
    assert "Mais uma vez, parabéns.\n\nCefor/Ifes — Seleções\n\nComo entrar" in corpo


@pytest.mark.parametrize(
    ("nome", "esperado"), [("Ana Ribeiro", "Ana"), ("  Zé  da Silva", "Zé"), ("", ""), (None, "")]
)
def test_so_o_primeiro_nome(nome, esperado):
    assert primeiro_nome(nome) == esperado


@pytest.mark.parametrize("nome", CARTAS)
def test_nenhuma_carta_promete_elogia_ou_supoe_genero(nome):
    """FR-13305."""
    assert re.findall(PROIBIDOS, compor(**CARTAS[nome])[1], re.I) == []


@pytest.mark.parametrize("nome", CARTAS)
def test_o_html_da_carta_diz_tudo_o_que_o_texto_diz(nome):
    assunto, corpo = compor(**CARTAS[nome])
    assert correio.carta_da_convocacao(corpo) is not None, "o texto não se leu como carta"
    html = correio.html_do_aviso(assunto=assunto, corpo=corpo, e_convocacao=True)
    for linha in corpo.split("\n"):
        if linha.strip() and linha != "—" and LINK not in linha:
            assert re.sub(r"\s+", " ", linha) in lido(html), linha
    assert LINK in html and "Abrir minha convocação" in html
    assert correio.ESTILOS["carta-titulo"] in html
    assert "Cefor · Seleções" in html, "o cabeçalho diz a unidade"


def test_so_o_aviso_da_convocacao_vira_carta():
    """D-004: o que a comissão escreve não muda de forma por ter "Parabéns!" num parágrafo."""
    assunto, corpo = compor(carta=PRIMEIRA)
    for html in (
        correio.html_do_aviso(assunto=assunto, corpo=corpo),
        correio.html_do_aviso(assunto=assunto, corpo=compor()[1], e_convocacao=True),
        correio.html_do_aviso(
            assunto=assunto, corpo="Parabéns!\n\nOutro texto.", e_convocacao=True
        ),
    ):
        assert correio.ESTILOS["carta-titulo"] not in html


def test_a_orientacao_com_paragrafos_a_mais_continua_na_carta():
    """O texto da comissão entra no quadro do passo, inteiro, com o prazo antes dele."""
    passo = texto.Passo("Comparecer", ("Onde: Sala 12\nQuando: às 9h", "O que levar está lá."))
    _, corpo = compor(carta=PRIMEIRA, passo=passo)
    carta = correio.carta_da_convocacao(corpo)
    assert carta.detalhes == ("Onde: Sala 12", "Quando: às 9h", "O que levar está lá.")
    assert carta.prazo.linhas == ("até segunda-feira, 28/12/2026, às 17h00.",)


def test_as_duas_formas_dizem_a_mesma_carta():
    """SC-6900: o texto da mensagem individual mora no arquivo dela, e o do aviso, no módulo."""
    arquivo = (RAIZ / "convocacao/templates/convocacao/mensagem/carta.txt").read_text()
    for carta in (Carta(), Carta(seguinte=True)):
        abertura = carta.abertura(instituicao="{{ instituicao }}", edital="{{ edital }}")
        caminho = carta.historia.removesuffix(f" {texto.SOBRE_O_IFES}")
        for frase in (carta.titulo, abertura, caminho, carta.despedida):
            assert frase in arquivo, frase
    comuns = (texto.SOBRE_O_IFES, texto.RESSALVA, texto.RESSALVA_DA_MATRICULA, texto.LEMA)
    for frase in (*comuns, texto.COMO_ENTRAR):
        assert frase in arquivo, frase
