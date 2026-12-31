"""O Apoio ao atendimento num navegador de verdade (236, SC-7201, SC-7204).

O que só o navegador mede: os dois gestos do e-mail até a pessoa, a resposta copiada, as páginas em
375 px sem rolagem horizontal, e nenhuma violação da política de conteúdo.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

from processo_seletivo.apoio.domain import nomes  # noqa: E402
from processo_seletivo.apoio.models import EnvioDeMensagem, TentativaNaoConcluida  # noqa: E402
from processo_seletivo.avisos.domain import nomes as dos_avisos  # noqa: E402
from tests.fixtures.cancelamento import enviar, preencher  # noqa: E402
from tests.fixtures.candidato import MARIA  # noqa: E402
from tests.integration.apoio.test_procura import pedir_codigo  # noqa: E402
from tests.interface.conftest import identificar  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

OUVIR_A_CSP = """
window.__violacoes = [];
document.addEventListener('securitypolicyviolation', (e) => {
  window.__violacoes.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline'));
});
"""
CODIGO = "7KQ2-M4XD"


@pytest.fixture
def cenario(settings, inscricao_de_maria):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    enviar(preencher(inscricao_de_maria))
    pedido = pedir_codigo("joana-com-um-endereco-bem-comprido-para-a-largura@gmial.com")
    EnvioDeMensagem.objects.create(
        tipo=nomes.CONFIRMACAO_DA_INSCRICAO,
        endereco=MARIA.email,
        pessoa=MARIA.subject,
        inscricao_id=inscricao_de_maria.pk,
        iniciado_em=timezone.now(),
        resultado=dos_avisos.FALHA_DEFINITIVA,
        detalhe_tecnico="SMTPRecipientsRefused 550: recusa definitiva",
        identificador="<1234567890.12345.1234567890123456789@exemplo.test>",
    )
    TentativaNaoConcluida.objects.create(
        ocorrida_em=timezone.now(),
        ato=nomes.ENVIAR_INSCRICAO,
        natureza=nomes.FALHA,
        motivo=nomes.MOTIVO_DA_FALHA,
        pessoa=MARIA.subject,
        edital_id=inscricao_de_maria.edital_id,
        correlacao="11111111-2222-4333-8444-555555555555",
        referencia=CODIGO,
    )
    return pedido


def _abrir(navegador, live_server, largura):
    cliente = Client()
    identificar(cliente, "silvia.apoio", ["apoio"])
    contexto = navegador.new_context(
        viewport={"width": largura, "height": 900},
        locale="pt-BR",
        permissions=["clipboard-read", "clipboard-write"],
    )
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


def _cabe(pagina):
    medidas = pagina.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
    assert medidas[0] <= medidas[1], (pagina.url, medidas)
    assert pagina.evaluate("window.__violacoes") == []


@pytest.mark.parametrize("largura", [1280, 375])
def test_do_email_ate_a_pessoa_em_dois_gestos(navegador, live_server, cenario, largura):
    pagina = _abrir(navegador, live_server, largura)
    pagina.goto(live_server.url + reverse("interface:apoio"))
    pagina.get_by_label("Procurar").fill(MARIA.email)
    pagina.keyboard.press("Enter")
    expect(pagina).to_have_url(live_server.url + reverse("interface:apoio"))
    _cabe(pagina)

    pagina.get_by_role("link", name="Maria Silva").click()
    expect(pagina.get_by_role("heading", name="Maria Silva")).to_be_visible()
    pagina.locator(".mensagens-enviadas summary", has_text="Confirmação da inscrição").click()
    expect(pagina.get_by_text("O servidor recusou o endereço em definitivo")).to_be_visible()
    _cabe(pagina)

    pagina.get_by_role("link", name=CODIGO).click()
    expect(pagina.get_by_text("O sistema falhou em")).to_be_visible()
    _cabe(pagina)

    pagina.goto(live_server.url + reverse("interface:apoio-endereco", args=[cenario.pk]))
    pagina.get_by_text("Resposta sugerida").click()
    pagina.get_by_role("button", name="Copiar").click()
    expect(pagina.locator("[data-situacao-da-copia]")).to_contain_text("Texto copiado")
    assert "peça um novo código" in pagina.evaluate("navigator.clipboard.readText()")
    _cabe(pagina)
