"""O alto contraste do sistema operacional num navegador de verdade (225, FR-12765).

Com `forced-colors`, o navegador tira os fundos e troca as cores. O que se perde não aparece no
servidor nem na folha: o botão que só tinha fundo vira texto, o selo se confunde com a frase, e o
item atual da barra fica igual aos outros. Cada tela confere o que ela perdia.
"""

import pytest

pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador")

from django.urls import reverse  # noqa: E402

from tests.fixtures import jornada_do_convocado as jornada  # noqa: E402
from tests.navegador.test_jornada_consolidada_do_convocado import fx, tela  # noqa: E402, F401
from tests.navegador.test_jornada_do_centro import (  # noqa: E402
    edital_do_cenario,
    sessao_da_presidencia,
)

pytestmark = pytest.mark.django_db(transaction=True)

BORDA = "(e) => getComputedStyle(e).borderTopWidth"
FUNDO = "() => getComputedStyle(document.body).backgroundColor"


def com_borda(pagina, seletor):
    alvo = pagina.locator(seletor).first
    alvo.wait_for()
    return alvo.evaluate(BORDA) != "0px"


def test_na_gestao_o_selo_o_botao_e_o_item_atual_continuam_se_vendo(
    navegador, live_server, settings, raiz_de_arquivos
):
    edital = edital_do_cenario("C11", settings)
    contexto = navegador.new_context(
        viewport={"width": 1366, "height": 900}, locale="pt-BR", forced_colors="active"
    )
    contexto.add_cookies([sessao_da_presidencia(live_server)])
    pagina = contexto.new_page()

    pagina.goto(live_server.url + reverse("interface:detalhe", args=[edital.id]))
    assert com_borda(pagina, ".situacao.s-PUBLICADO")
    assert com_borda(pagina, ".cc-marca.sua")
    bordas = pagina.locator(".secoes-da-gestao nav a").evaluate_all(
        "(itens) => itens.map((e) => [e.hasAttribute('aria-current'),"
        " getComputedStyle(e).borderLeftColor])"
    )
    fundo = pagina.evaluate(FUNDO)
    assert {cor == fundo for atual, cor in bordas if not atual} == {True}
    assert {cor == fundo for atual, cor in bordas if atual} == {False}

    pagina.goto(live_server.url + reverse("interface:pagina-anterior", args=[edital.id]))
    assert com_borda(pagina, ".marca-sua")

    pagina.goto(live_server.url + reverse("interface:comissao", args=[edital.processo_id]))
    assert com_borda(pagina, ".situacao.s-PRESIDENTE")
    assert com_borda(pagina, "main button.botao")

    # A entrada marcava o foco só com a sombra, que o alto contraste apaga.
    pagina.goto(live_server.url + reverse("interface:identificar-demonstracao"))
    campo = pagina.locator(".avancado input[type=text]").first
    pagina.locator(".avancado > summary").first.click()
    campo.focus()
    assert campo.evaluate("(e) => getComputedStyle(e).outlineStyle") != "none"


def test_no_portal_o_botao_principal_continua_sendo_botao(tela, fx):  # noqa: F811
    cenario = jornada.montar("C1", fx)
    with cenario.relogio():
        pagina = tela.candidato(cenario.pessoa, viewport={"width": 1366, "height": 900})
        pagina.emulate_media(forced_colors="active")

        pagina.goto(tela.servidor.url + reverse("portal:vitrine"))
        assert com_borda(pagina, "button.principal")
        assert com_borda(pagina, ".marca-situacao")

        pagina.goto(tela.servidor.url + reverse("portal:convocacao", args=[cenario.pessoa.id]))
        assert com_borda(pagina, "a.principal")
