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
#: **O critério de "bloco de ajuda"** (achado 7 do code review do #671): o `<details>` de ajuda
#: **da tela**, que se repete com o mesmo título em várias telas — o glossário ("Termos desta
#: tela"), o modo de preencher, o porquê do ato, o passo e o que vem depois, o alcance da prévia.
#: Ficam fora os blocos que respondem **uma pergunta** própria daquela tela ("Onde encontro as
#: outras operações?", em Minhas atividades; "O que é a ocupação?", na convocação): não são a ajuda
#: da tela, e a linha do Guia dentro deles responderia outra pergunta. Tela sem bloco de ajuda fica
#: sem link (FR-10731), e a lacuna vai para o guia de curadoria.
BLOCO = re.compile(
    r"<summary[^>]*>(?:Entenda o ato|Termos desta tela|Como preencher estes campos|"
    r"Entenda os passos do sorteio|O que esta prévia simula, e o que não|Ajuda desta tela)"
)
TAG = re.compile(r"{%\s*passo_a_passo\b")
INCLUDE = re.compile(r'{%\s*include\s+"interface/([\w-]+\.html)"[^%]*%}')

#: Os blocos recolhidos de ajuda em 21/12/2026. Um bloco novo é decisão da spec da tela, e não do
#: Guia. A página de uma lista perdeu o glossário na 273: a tela diz as coisas sem o termo.
BLOCOS = 20
#: Os arquivos que receberam a linha, e o bloco escolhido (FR-10732). As prévias da classificação e
#: do sorteio ficam de fora: são fragmentos que a tela pede por conta própria, e a tela delas já
#: tem a linha no bloco de "Como preencher".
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
    "marco.html": "Ajuda desta tela",
    "matriculas.html": "Termos desta tela",
    "ocupacao.html": "Termos desta tela",
    "resultados_da_etapa.html": "Entenda o ato",
    "sorteio.html": "Entenda os passos do sorteio",
}


def _ler(nome):
    return (TEMPLATES / nome).read_text(encoding="utf-8")


def _expandido(nome, caminho=()):
    """O template com os parciais que ele inclui no lugar do `{% include %}`, recursivamente."""
    if nome in caminho:
        return ""
    return INCLUDE.sub(
        lambda m: _expandido(m.group(1), (*caminho, nome))
        if (TEMPLATES / m.group(1)).exists()
        else m.group(0),
        _ler(nome),
    )


def _fora_de_laco(texto, posicao):
    antes = texto[:posicao]
    return len(re.findall(r"{%\s*for\b", antes)) == len(re.findall(r"{%\s*endfor", antes))


def test_nenhum_bloco_de_ajuda_novo():
    """SC-4504, FR-10731."""
    assert sum(len(BLOCO.findall(_ler(p.name))) for p in TEMPLATES.glob("*.html")) == BLOCOS


def test_a_tag_esta_uma_vez_no_bloco_escolhido():
    """FR-10730, FR-10732: no primeiro bloco do tipo escolhido, uma vez por arquivo."""
    com_tag = {p.name for p in TEMPLATES.glob("*.html") if TAG.search(_ler(p.name))}
    assert com_tag == set(COM_A_LINHA)
    for nome, titulo in COM_A_LINHA.items():
        texto = _ler(nome)
        (achada,) = TAG.finditer(texto)
        bloco = texto.rfind("<summary", 0, achada.start())
        assert texto[bloco : achada.start()].split(">", 1)[1].startswith(titulo), nome
        assert "</details>" not in texto[bloco : achada.start()], nome


def test_toda_tela_com_bloco_de_ajuda_tem_a_linha_uma_vez_e_fora_de_laco():
    """Segue os `{% include %}` (achado 3): o parcial conta na tela que o inclui, e o laço de quem
    inclui também conta. Fragmentos (`_*.html`) não são tela."""
    for caminho in TEMPLATES.glob("*.html"):
        if caminho.name.startswith("_"):
            continue
        texto = _expandido(caminho.name)
        if not BLOCO.search(texto):
            continue
        tags = list(TAG.finditer(texto))
        assert len(tags) == 1, (caminho.name, len(tags))
        assert _fora_de_laco(texto, tags[0].start()), caminho.name


def _desenhar(caminho):
    requisicao = RequestFactory().get(caminho)
    requisicao.resolver_match = resolve(caminho)
    return Template("{% load interface_extras %}{% passo_a_passo %}").render(
        Context({"request": requisicao})
    )


def _desenhar_com(rota, **parametros):
    argumentos = " ".join(f'{chave}="{valor}"' for chave, valor in parametros.items())
    return Template(
        '{% load interface_extras %}{% passo_a_passo rota="' + rota + '" ' + argumentos + " %}"
    ).render(Context({"request": RequestFactory().get("/")}))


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


EDITAL = "00000000-0000-0000-0000-000000000001"


def test_duas_etapas_da_mesma_rota_sao_telas_diferentes(monkeypatch):
    """Achado 2: um tutorial do Cronograma não ganha link nas outras etapas da composição."""
    from processo_seletivo.guia import catalogo

    (tutorial,) = catalogo.ler(
        """
[[tutorial]]
id = "montar-o-cronograma"
titulo = "Montar o cronograma"
resumo = "Quando o Edital está em composição."
papeis = ["elaborador"]
cenario = "C01"
specs = ["002"]

[[tutorial.passo]]
texto = "Em «Cronograma», acrescente os eventos."
tela = "interface:compor-etapa"
parametros = { etapa = "cronograma" }
"""
    )
    monkeypatch.setattr(catalogo, "tutoriais", lambda: (tutorial,))
    cronograma = reverse("interface:compor-etapa", args=[EDITAL, "cronograma"])
    perfis = reverse("interface:compor-etapa", args=[EDITAL, "perfis"])
    assert "Montar o cronograma" in _desenhar(cronograma)
    assert _desenhar(perfis).strip() == ""
    # O parcial que o fragmento do marco também desenha diz a página dele.
    assert _desenhar_com("interface:compor-etapa", etapa="cronograma").strip() != ""
    assert _desenhar_com("interface:compor-etapa", etapa="classificacao").strip() == ""


def test_o_parcial_do_marco_diz_a_pagina_da_classificacao():
    """O fragmento do htmx (`interface:fragmento-marco`) desenha o parcial com outra requisição; a
    linha continua sendo a da Classificação, e não some quando a pessoa acrescenta um marco."""
    assert '{% passo_a_passo rota="interface:compor-etapa" etapa="classificacao" %}' in _ler(
        "_como_preencher_o_marco.html"
    )
