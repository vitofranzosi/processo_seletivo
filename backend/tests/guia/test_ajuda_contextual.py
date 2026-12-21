"""A ajuda contextual: o link ao passo a passo, nos blocos que as telas já têm (203, FR-10730 a
10732).

Nenhuma tela ganha bloco por causa do Guia (FR-10731, SC-4504), e a tag vai **uma vez por tela**,
fora de laço, no bloco da preferência da FR-10732. O parcial de bloco
(`_como_preencher_o_marco.html`) conta como da tela que o inclui (achado C6).
"""

import re
from pathlib import Path

from django.template import Context, Template
from django.test import RequestFactory
from django.urls import resolve, reverse

TEMPLATES = (
    Path(__file__).resolve().parents[2]
    / "processo_seletivo"
    / "interface"
    / "templates"
    / "interface"
)
BLOCO = re.compile(
    r"<summary[^>]*>(?:Entenda o ato|Termos desta tela|Como preencher estes campos|"
    r"O que este passo pede, e o que vem depois|O que esta prévia simula, e o que não)"
)
TAG = "{% passo_a_passo %}"

#: Os blocos recolhidos de ajuda em 21/12/2026. Um bloco novo é decisão da spec da tela, e não do
#: Guia.
BLOCOS = 24
#: As telas que receberam a linha, e o bloco escolhido (FR-10732). As prévias da classificação e do
#: sorteio ficam de fora: são fragmentos que a tela pede por conta própria, e a tela delas já tem a
#: linha no bloco de "Como preencher".
COM_A_LINHA = {
    "_como_preencher_o_marco.html": "Como preencher estes campos",
    "centro_do_edital.html": "Entenda o ato",
    "compor_anexos.html": "Como preencher estes campos",
    "compor_cronograma.html": "Como preencher estes campos",
    "compor_etapas.html": "Como preencher estes campos",
    "compor_inscricao.html": "Como preencher estes campos",
    "compor_perfis.html": "Como preencher estes campos",
    "convocacao.html": "Termos desta tela",
    "corte.html": "Termos desta tela",
    "corte_historico.html": "Termos desta tela",
    "marco.html": "Termos desta tela",
    "matriculas.html": "Termos desta tela",
    "ocupacao.html": "Termos desta tela",
    "ordenacao.html": "Termos desta tela",
    "resultados_da_etapa.html": "Entenda o ato",
    "sorteio.html": "O que este passo pede, e o que vem depois",
}


def _ler(nome):
    return (TEMPLATES / nome).read_text(encoding="utf-8")


def test_nenhum_bloco_de_ajuda_novo():
    """SC-4504, FR-10731."""
    assert sum(len(BLOCO.findall(_ler(p.name))) for p in TEMPLATES.glob("*.html")) == BLOCOS


def test_a_tag_esta_uma_vez_no_bloco_escolhido_e_fora_de_laco():
    """FR-10730, FR-10732: no primeiro bloco do tipo escolhido, uma vez, e nunca num `for`."""
    com_tag = {p.name for p in TEMPLATES.glob("*.html") if TAG in _ler(p.name)}
    assert com_tag == set(COM_A_LINHA)
    for nome, titulo in COM_A_LINHA.items():
        texto = _ler(nome)
        assert texto.count(TAG) == 1, nome
        posicao = texto.index(TAG)
        bloco = texto.rfind("<summary", 0, posicao)
        assert texto[bloco:posicao].split(">", 1)[1].startswith(titulo), nome
        assert "</details>" not in texto[bloco:posicao], nome
        antes = texto[:posicao]
        assert len(re.findall(r"{%\s*for\b", antes)) == len(re.findall(r"{%\s*endfor", antes)), nome


def _desenhar(caminho):
    requisicao = RequestFactory().get(caminho)
    requisicao.resolver_match = resolve(caminho)
    return Template("{% load interface_extras %}{% passo_a_passo %}").render(
        Context({"request": requisicao})
    )


def test_com_o_catalogo_vazio_nenhuma_tela_muda():
    assert _desenhar(reverse("interface:minhas-etapas")).strip() == ""


def test_a_linha_leva_aos_tutoriais_que_citam_a_tela(catalogo_de_teste):
    """FR-10730: o título, e o endereço que abre o tutorial no Guia (FR-10725)."""
    linha = _desenhar(reverse("interface:minhas-etapas"))
    assert "Passo a passo no Guia do GPS:" in linha
    assert "Decidir um recurso e acompanhar a decisão" in linha
    assert (
        'href="/gestao/guia?abrir=decidir-recurso-demonstrativo#tutorial-decidir-recurso-demonstrativo"'
        in linha
    )
    assert _desenhar(reverse("interface:agenda")).strip() == ""


def test_a_linha_some_com_a_configuracao_desligada(catalogo_de_teste, monkeypatch):
    """FR-10714: o tutorial que depende do desligado some também daqui."""
    import dataclasses

    from processo_seletivo.guia import catalogo

    (tutorial,) = catalogo_de_teste
    preso = dataclasses.replace(tutorial, requer_configuracao=("CONFIGURACAO_QUE_NAO_EXISTE",))
    monkeypatch.setattr(catalogo, "tutoriais", lambda: (preso,))
    assert _desenhar(reverse("interface:minhas-etapas")).strip() == ""
