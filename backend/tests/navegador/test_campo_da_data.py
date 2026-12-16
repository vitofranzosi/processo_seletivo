"""A máscara e o calendário da data de nascimento num navegador de verdade (191, US4 e US5).

O que o servidor promete ao script está em `tests/integration/identidade/test_campo_da_data.py`.
Aqui está o que a pessoa faz: digitar só números, colar, corrigir no meio, escolher no calendário
com o mouse e só com o teclado, a 375 px — e sem nenhuma violação da CSP.
"""

from datetime import date

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.identidade.application import associacao  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

OUVIR_A_CSP = """
window.__violacoes = [];
document.addEventListener('securitypolicyviolation', (e) => {
  window.__violacoes.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline'));
});
"""


@pytest.fixture
def pagina(navegador, live_server):
    identidade = associacao.criar_identidade_com("datas@exemplo.test", "datas@exemplo.test")
    cliente = Client()
    sessao = cliente.session
    sessao["portal_identidade"] = str(identidade.pk)
    sessao.save()
    # 375 px: o calendário tem de caber no celular estreito (UX-1160).
    contexto = navegador.new_context(viewport={"width": 375, "height": 740})
    contexto.add_cookies(
        [{"name": "sessionid", "value": cliente.cookies["sessionid"].value, "url": live_server.url}]
    )
    contexto.add_init_script(OUVIR_A_CSP)
    atual = contexto.new_page()
    atual.set_default_timeout(10_000)
    atual.goto(live_server.url + reverse("portal:meus-dados"))
    yield atual
    assert atual.evaluate("window.__violacoes") == []
    contexto.close()


def _campo(pagina):
    return pagina.locator("#data_nascimento")


def _limites(pagina):
    campo = _campo(pagina)
    return (
        date.fromisoformat(campo.get_attribute("data-minima")),
        date.fromisoformat(campo.get_attribute("data-maxima")),
    )


# --- Máscara (US4) ----------------------------------------------------------------------------


def test_so_numeros_viram_a_data_com_barras(pagina):
    """FR-9340, SC-3173: oito dígitos, nenhuma barra digitada."""
    _campo(pagina).press_sequentially("07031998")

    expect(_campo(pagina)).to_have_value("07/03/1998")


def test_as_barras_digitadas_nao_duplicam_e_o_dia_curto_ganha_zero(pagina):
    """FR-9340: quem digita as barras, inclusive `7/3/1998`, que o servidor aceita."""
    _campo(pagina).press_sequentially("07/03/1998")
    expect(_campo(pagina)).to_have_value("07/03/1998")

    _campo(pagina).fill("")
    _campo(pagina).press_sequentially("7/3/1998")
    expect(_campo(pagina)).to_have_value("7/3/1998")
    pagina.locator("#nome").focus()
    expect(_campo(pagina)).to_have_value("07/03/1998")


def test_o_formato_do_preenchimento_automatico_vira_dia_mes_ano(pagina):
    """FR-9342: alguns navegadores preenchem `bday` como `aaaa-mm-dd`."""
    _campo(pagina).fill("1998-03-07")

    expect(_campo(pagina)).to_have_value("07/03/1998")


def test_apagar_funciona_ate_o_fim(pagina):
    """FR-9341: nenhuma barra prende o cursor."""
    _campo(pagina).press_sequentially("07031998")
    for _ in range(10):
        _campo(pagina).press("Backspace")

    expect(_campo(pagina)).to_have_value("")


def test_corrigir_no_meio_nao_joga_o_cursor_para_o_fim(pagina):
    """UX-1163: trocar o mês sem perder o ano."""
    _campo(pagina).press_sequentially("07031998")
    _campo(pagina).evaluate("campo => campo.setSelectionRange(5, 5)")
    _campo(pagina).press("Backspace")
    _campo(pagina).press("Backspace")
    _campo(pagina).press_sequentially("04")

    expect(_campo(pagina)).to_have_value("07/04/1998")
    assert _campo(pagina).evaluate("campo => campo.selectionStart") == 5


@pytest.mark.parametrize(("cursor", "tecla"), [(3, "Backspace"), (2, "Delete")])
def test_apagar_a_barra_nao_embaralha_a_data(pagina, cursor, tecla):
    """FR-9341: a barra apagada volta, e o mês não se perde (no PR #610, virava 07/19/98)."""
    _campo(pagina).press_sequentially("07031998")
    _campo(pagina).evaluate(f"campo => campo.setSelectionRange({cursor}, {cursor})")
    _campo(pagina).press(tecla)

    expect(_campo(pagina)).to_have_value("07/03/1998")


# --- Calendário (US5) -------------------------------------------------------------------------


def test_o_calendario_comeca_pelo_ano_e_chega_a_data_em_quatro_escolhas(pagina):
    """FR-9343, FR-9345, SC-3174: década, ano, mês e dia; depois o campo, com o foco nele."""
    pagina.get_by_role("button", name="Escolher no calendário").click()
    dialogo = pagina.get_by_role("dialog")
    expect(dialogo.get_by_role("heading", name="Escolha o ano")).to_be_visible()

    dialogo.get_by_role("button", name="Anos de 1980 a 1989").click()
    dialogo.get_by_role("button", name="1985", exact=True).click()
    expect(dialogo.get_by_role("heading", name="Escolha o mês")).to_be_visible()
    expect(dialogo.get_by_text("Ano 1985.")).to_be_visible()
    dialogo.get_by_role("button", name="março de 1985").click()
    expect(dialogo.get_by_role("heading", name="Escolha o dia")).to_be_visible()
    dialogo.get_by_role("button", name="7 de março de 1985", exact=True).click()

    expect(dialogo).to_be_hidden()
    expect(_campo(pagina)).to_have_value("07/03/1985")
    expect(_campo(pagina)).to_be_focused()


def test_o_calendario_abre_na_data_do_campo(pagina):
    """FR-9344: a data válida do campo é o ponto de partida."""
    _campo(pagina).fill("07/03/1985")
    pagina.get_by_role("button", name="Escolher no calendário").click()
    dialogo = pagina.get_by_role("dialog")

    expect(dialogo.get_by_role("heading", name="Escolha o dia")).to_be_visible()
    expect(dialogo.get_by_role("button", name="7 de março de 1985", exact=True)).to_have_attribute(
        "aria-current", "date"
    )

    dialogo.get_by_role("button", name="Voltar").click()
    expect(dialogo.get_by_role("heading", name="Escolha o mês")).to_be_visible()


def test_hoje_e_o_que_passa_dos_limites_nao_se_escolhem(pagina):
    """FR-9346: o último dia é ontem, e o primeiro é o da regra dos 120 anos."""
    minima, maxima = _limites(pagina)
    pagina.get_by_role("button", name="Escolher no calendário").click()
    dialogo = pagina.get_by_role("dialog")

    decada = maxima.year // 10 * 10
    dialogo.get_by_role("button", name=f"Anos de {decada} a {maxima.year}").click()
    dialogo.get_by_role("button", name=str(maxima.year), exact=True).click()
    meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
             "setembro", "outubro", "novembro", "dezembro"]  # fmt: skip
    nome = meses[maxima.month - 1]
    dialogo.get_by_role("button", name=f"{nome} de {maxima.year}").click()

    ontem = dialogo.get_by_role(
        "button", name=f"{maxima.day} de {nome} de {maxima.year}", exact=True
    )
    expect(ontem).to_be_enabled()
    hoje = date.fromordinal(maxima.toordinal() + 1)
    if hoje.month == maxima.month:  # no dia 1º, hoje está no mês seguinte, que nem se abre
        expect(
            dialogo.get_by_role("button", name=f"{hoje.day} de {nome} de {maxima.year}", exact=True)
        ).to_be_disabled()

    dialogo.get_by_role("button", name="Voltar").click()
    dialogo.get_by_role("button", name="Voltar").click()
    dialogo.get_by_role("button", name="Voltar").click()
    ultima = dialogo.get_by_role(
        "button", name=f"Anos de {minima.year} a {minima.year // 10 * 10 + 9}"
    )
    expect(ultima).to_be_visible()


def test_so_com_o_teclado(pagina):
    """UX-1160: Enter abre, as setas andam, Esc fecha sem mudar nada e o foco volta ao botão."""
    _campo(pagina).fill("")
    botao = pagina.get_by_role("button", name="Escolher no calendário")
    botao.focus()
    pagina.keyboard.press("Enter")
    dialogo = pagina.get_by_role("dialog")
    expect(dialogo).to_be_visible()

    primeira = dialogo.locator(".grade-do-calendario button").nth(0)
    segunda = dialogo.locator(".grade-do-calendario button").nth(1)
    expect(primeira).to_be_focused()
    pagina.keyboard.press("ArrowRight")
    expect(segunda).to_be_focused()
    pagina.keyboard.press("Enter")
    expect(dialogo.get_by_role("heading", name="Escolha o ano")).to_be_visible()

    pagina.keyboard.press("Escape")
    expect(dialogo).to_be_hidden()
    expect(botao).to_be_focused()
    expect(_campo(pagina)).to_have_value("")


def test_o_calendario_cabe_em_375_px(pagina):
    pagina.get_by_role("button", name="Escolher no calendário").click()
    largura = pagina.evaluate("document.documentElement.scrollWidth")

    assert largura <= 375
