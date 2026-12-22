"""A suspensão e a retomada das inscrições num navegador de verdade (194, SC-3400, SC-3408, T064).

O que só o navegador mede, e o cliente de teste não vê:

- **a página única** (UX-1402): o motivo, a prévia, e o botão de publicar que desabilita quando o
  motivo muda depois da prévia (sem o script, é o servidor que recusa);
- **os cenários 1 e 2 do quickstart**: suspender pelo cartão "Precisa fazer outra coisa?" (desde a
  `198`; antes, "Interromper o Edital"), ler a página
  pública no celular, retomar, e a página voltar;
- **o celular**: a página pública e a de suspender a 375 px, sem rolagem horizontal;
- **a CSP**: nenhuma violação, que no servidor não deixa rastro.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.inscricoes.models import (  # noqa: E402
    RetomadaDasInscricoes,
    SuspensaoDasInscricoes,
)
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE  # noqa: E402
from tests.interface.conftest import identificar  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

OUVIR_A_CSP = """
window.__violacoes = [];
document.addEventListener('securitypolicyviolation', (e) => {
  window.__violacoes.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline'));
});
"""


@pytest.fixture
def edital(settings, selecao):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    return selecao


def _pagina(navegador, live_server, largura=1280, altura=900, *, com_sessao=True):
    contexto = navegador.new_context(viewport={"width": largura, "height": altura}, locale="pt-BR")
    if com_sessao:
        cliente = Client()
        identificar(cliente, "gustavo.gestor", ["gestor"])
        contexto.add_cookies(
            [
                {
                    "name": "sessionid",
                    "value": cliente.cookies["sessionid"].value,
                    "url": live_server.url,
                }
            ]
        )
    contexto.add_init_script(OUVIR_A_CSP)
    return contexto.new_page()


def _sem_rolagem_horizontal(pagina):
    largura = pagina.evaluate(
        "[document.documentElement.scrollWidth, document.documentElement.clientWidth]"
    )
    assert largura[0] <= largura[1], largura


def _publicar(pagina, motivo, botao):
    pagina.locator("#motivo").fill(motivo)
    pagina.locator("#autoridade").select_option(str(AUTORIDADE_DA_SUITE))
    pagina.get_by_role("button", name="Ver a prévia").click()
    publicar = pagina.get_by_role("button", name=botao)
    expect(publicar).to_be_enabled()
    return publicar


def test_suspender_ler_no_celular_e_retomar(navegador, live_server, edital):
    gestao = _pagina(navegador, live_server)
    gestao.goto(live_server.url + reverse("interface:detalhe", args=[edital.id]))

    # Cenário 1: pelo cartão "Precisa fazer outra coisa?", que diz a ação reversível (198).
    cartao = gestao.locator("#outra-coisa")
    expect(cartao.get_by_text("reversível: a retomada é publicada", exact=False)).to_be_visible()
    cartao.get_by_role("link", name="Suspender as inscrições").click()
    expect(gestao.get_by_role("heading", name="O que a suspensão faz")).to_be_visible()
    publicar = _publicar(
        gestao, "Reavaliação da viabilidade de um dos polos.", "Publicar a suspensão"
    )
    # Mudou o motivo depois da prévia: o botão espera a prévia nova.
    gestao.locator("#motivo").fill("Reavaliação da viabilidade de um dos polos de oferta.")
    expect(publicar).to_be_disabled()
    expect(gestao.locator("#mudou-depois-da-previa")).to_be_visible()
    _publicar(
        gestao, "Reavaliação da viabilidade de um dos polos de oferta.", "Publicar a suspensão"
    ).click()
    expect(
        gestao.get_by_text("Inscrições suspensas. Suspensão das inscrições nº 1")
    ).to_be_visible()
    assert gestao.evaluate("window.__violacoes") == []
    assert SuspensaoDasInscricoes.objects.filter(edital=edital).count() == 1

    # O candidato lê no celular, sem sessão.
    celular = _pagina(navegador, live_server, 375, 812, com_sessao=False)
    celular.goto(live_server.url + reverse("portal:selecao", args=[edital.id]))
    expect(celular.get_by_text("Inscrições suspensas desde")).to_be_visible()
    expect(celular.get_by_text("Suspensa", exact=True)).to_be_visible()
    _sem_rolagem_horizontal(celular)
    assert celular.evaluate("window.__violacoes") == []

    # A página de retomar, no celular da gestão também.
    estreita = _pagina(navegador, live_server, 375, 812)
    estreita.goto(live_server.url + reverse("interface:retomar-inscricoes", args=[edital.id]))
    expect(estreita.get_by_role("heading", name="O que a retomada faz")).to_be_visible()
    _sem_rolagem_horizontal(estreita)

    # Cenário 2: retomar, e a página volta.
    gestao.goto(live_server.url + reverse("interface:retomar-inscricoes", args=[edital.id]))
    _publicar(gestao, "Polo de oferta confirmado pela direção.", "Publicar a retomada").click()
    expect(gestao.get_by_text("Inscrições retomadas.")).to_be_visible()
    assert RetomadaDasInscricoes.objects.count() == 1

    celular.goto(live_server.url + reverse("portal:selecao", args=[edital.id]))
    expect(celular.get_by_text("Inscrições abertas", exact=False).first).to_be_visible()
    lista = celular.locator(".documentos-do-edital").inner_text()
    assert lista.index("Retomada das inscrições nº 1") < lista.index(
        "Suspensão das inscrições nº 1"
    )
    assert gestao.evaluate("window.__violacoes") == []
