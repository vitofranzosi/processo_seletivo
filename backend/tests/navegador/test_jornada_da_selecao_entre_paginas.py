"""A seleção de inscrições que atravessa páginas, num navegador de verdade (293, FR-20024).

O que só o navegador mede: a barra conta as que não estão na página, a aba lembra a seleção de uma
página a outra, o envio leva todas, e o nome de ninguém fica guardado no navegador.
"""

import re

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.avaliacoes.models import Atribuicao  # noqa: E402
from tests.fixtures.comissao import inscrever  # noqa: E402
from tests.fixtures.mesa import distribuir_para  # noqa: E402
from tests.fixtures.resultado import montar_etapa_de_leitura_unica  # noqa: E402
from tests.interface.conftest import identificar  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def etapa(settings, gestor, api_client, manager_headers):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    cenario = montar_etapa_de_leitura_unica(
        gestor,
        api_client,
        manager_headers,
        seed=2950,
        codigo="2950",
        avaliadores=("joao", "ana", "rui"),
    )
    cenario = {**cenario, "etapa": cenario["primeira"]}
    distribuir_para(cenario, gestor, ["joao"], inscrever(cenario["edital"], 40))
    return cenario


@pytest.fixture
def pagina(navegador, live_server, etapa):
    cliente = Client()
    identificar(cliente, "maria", [])
    contexto = navegador.new_context(viewport={"width": 1280, "height": 900}, locale="pt-BR")
    contexto.add_cookies(
        [
            {
                "name": "sessionid",
                "value": cliente.cookies["sessionid"].value,
                "url": live_server.url,
            }
        ]
    )
    contexto.add_init_script(
        "window.__violacoes=[];document.addEventListener('securitypolicyviolation',"
        "e=>window.__violacoes.push(e.violatedDirective))"
    )
    return contexto.new_page()


def test_a_selecao_atravessa_paginas_e_filtros_e_o_envio_leva_todas(pagina, live_server, etapa):
    tela = live_server.url + reverse(
        "interface:distribuicao", args=[etapa["edital"].id, etapa["etapa"]]
    )
    quantas = pagina.locator("[data-quantas]")
    pagina.goto(tela + "?avaliador=joao")
    expect(quantas).to_have_text("Nenhuma inscrição selecionada.")

    pagina.locator("#quantas-primeiras").fill("27")
    pagina.get_by_role("button", name="Selecionar", exact=True).click()
    expect(quantas).to_have_text("27 inscrições selecionadas · 2 fora desta página")

    # Na página seguinte, as duas vêm marcadas, e tirar uma vale para o todo.
    pagina.get_by_role("link", name="Próxima").click()
    expect(pagina.locator('tbody input[name="inscricao_id"]:checked')).to_have_count(2)
    pagina.locator('tbody input[name="inscricao_id"]:checked').first.uncheck()
    expect(quantas).to_have_text("26 inscrições selecionadas · 25 fora desta página")

    # Num filtro sem ninguém, e na tela recolhida, a seleção continua à vista.
    pagina.goto(tela + "?q=ninguem")
    expect(quantas).to_have_text("26 inscrições selecionadas · 26 fora desta página")
    pagina.goto(tela)
    expect(quantas).to_be_visible()

    pagina.get_by_role("button", name="Ver selecionadas").click()
    expect(pagina.locator("[data-relacao] li")).to_have_count(26)
    pagina.locator("[data-relacao] li button").first.click()
    expect(quantas).to_have_text("25 inscrições selecionadas · 1 fora desta página")
    # O foco segue para a próxima da relação, e não se perde no alto da página.
    expect(pagina.locator("[data-relacao] li button").first).to_be_focused()
    expect(pagina.locator("[data-relacao] li")).to_have_count(25)
    guardado = pagina.evaluate("JSON.stringify(sessionStorage)")
    assert re.findall(r"[0-9a-f-]{36}", guardado) and "Pessoa" not in guardado
    assert "INS-" not in guardado

    # Um número inválido nas "primeiras" não segura os atos: o campo não é do formulário deles.
    pagina.goto(tela + "?pagina=2")
    pagina.locator("#quantas-primeiras").fill("999")
    with pagina.expect_navigation():
        pagina.get_by_role("button", name="Retirar as selecionadas").click()
    with pagina.expect_navigation():
        pagina.get_by_role("button", name="Retirar 25 avaliações").click()

    assert Atribuicao.objects.filter(etapa_id=etapa["etapa"], ativo=True).count() == 15
    # Feito o ato, a seleção acabou.
    pagina.goto(tela + "?pagina=1")
    expect(quantas).to_have_text("Nenhuma inscrição selecionada.")
    assert pagina.evaluate("window.__violacoes") == []


def test_a_relacao_aberta_acompanha_a_selecao(pagina, live_server, etapa):
    """Aberta, ela não fica para trás da barra; e quem foi tirada não volta numa resposta lenta."""
    pagina.goto(
        live_server.url
        + reverse("interface:distribuicao", args=[etapa["edital"].id, etapa["etapa"]])
        + "?pagina=1"
    )
    relacao = pagina.locator("[data-relacao] li")
    selecionar = pagina.get_by_role("button", name="Selecionar", exact=True)
    pagina.locator("#quantas-primeiras").fill("5")
    selecionar.click()
    pagina.get_by_role("button", name="Ver selecionadas").click()
    expect(relacao).to_have_count(5)
    pagina.locator("#quantas-primeiras").fill("8")
    selecionar.click()
    expect(relacao).to_have_count(8)

    def devagar(rota):
        pagina.wait_for_timeout(600)
        rota.continue_()

    pagina.route("**/selecao", devagar)
    pagina.locator('tbody input[name="inscricao_id"]').nth(7).uncheck()
    relacao.first.get_by_role("button").click()
    pagina.wait_for_timeout(1200)
    expect(pagina.locator("[data-quantas]")).to_have_text("6 inscrições selecionadas")
    expect(relacao.first.get_by_role("button")).to_be_focused()


def test_desmarcar_todos_para_passar_a_uma_pessoa(pagina, live_server, etapa, gestor):
    inscrever(etapa["edital"], 3, primeiro=900)
    pagina.goto(
        live_server.url
        + reverse("interface:distribuicao", args=[etapa["edital"].id, etapa["etapa"]])
    )
    marcados = pagina.locator('input[id^="rodizio-"]:checked')
    expect(marcados).to_have_count(3)

    grupo = pagina.locator("form.gesto-de-distribuir")
    grupo.get_by_role("button", name="Desmarcar todos").click()
    expect(marcados).to_have_count(0)
    grupo.get_by_role("button", name="Marcar todos").click()
    expect(marcados).to_have_count(3)
