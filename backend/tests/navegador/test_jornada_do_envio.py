"""O toque em "Enviar inscrição" na conexão lenta: um pedido só, e a tela diz o que faz (279)."""

import json

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.inscricoes.application.rascunho import (  # noqa: E402
    anexar_documento,
    gravar_dados,
)
from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from processo_seletivo.portal.identidade import contrato_de  # noqa: E402
from tests.fixtures.candidato import MODALIDADE_AC, TELEFONE, pdf  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa  # noqa: E402
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.fixture
def revisao(tela, selecao):
    """A revisão aberta no celular, com tudo preenchido e as declarações marcadas."""
    pessoa = Pessoa(selecao).ate_abrir()
    inscricao, identidade = pessoa.inscricao(), contrato_de(pessoa.conta)
    inscricao = gravar_dados(
        identidade=identidade,
        inscricao=inscricao,
        dados={"telefone": TELEFONE, "modality_id": MODALIDADE_AC},
    )
    for requisito in (DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL):
        anexar_documento(
            identidade=identidade, inscricao=inscricao, requirement_id=requisito, arquivo=pdf()
        )
    pagina = tela._nova(CELULAR)
    cookie = pessoa.client.cookies["sessionid"].value
    pagina.context.add_cookies([{"name": "sessionid", "value": cookie, "url": tela.servidor.url}])
    pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{inscricao.pk}/revisao")
    pagina.locator("#veracidade").check()
    pagina.locator("#ciencia").check()
    return pagina


def test_a_tela_diz_que_esta_enviando_e_o_segundo_toque_nao_manda_outro(revisao):
    # A página conta o que mostrou: o navegador não responde ao teste enquanto espera a resposta.
    revisao.evaluate(
        """() => setInterval(() => {
          const dito = document.querySelector("[data-enquanto-envia]").textContent;
          if (dito) localStorage.setItem("dito", JSON.stringify(dito));
        }, 50)"""
    )
    pedidos = []
    revisao.on("request", lambda p: pedidos.append(p.url) if p.method == "POST" else None)
    lenta = revisao.context.new_cdp_session(revisao)
    lenta.send("Network.enable")
    lenta.send(
        "Network.emulateNetworkConditions",
        {"offline": False, "latency": 800, "downloadThroughput": -1, "uploadThroughput": -1},
    )
    botao = revisao.get_by_role("button", name="Enviar inscrição")
    botao.scroll_into_view_if_needed()
    caixa = botao.bounding_box()
    onde = caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2
    revisao.mouse.click(*onde)
    revisao.mouse.click(*onde)
    revisao.wait_for_url("**/comprovante")

    assert json.loads(revisao.evaluate("localStorage.getItem('dito')")) == (
        "Enviando sua inscrição… Não feche esta página."
    )
    assert len(pedidos) == 1
    assert Inscricao.objects.get().status == Inscricao.Status.SUBMETIDA


def test_sem_as_declaracoes_nada_se_diz_enviado(revisao):
    """O navegador barra o formulário incompleto, e a tela não pode dizer que está enviando."""
    revisao.locator("#ciencia").uncheck()

    revisao.get_by_role("button", name="Enviar inscrição").click()

    expect(revisao.locator("[data-enquanto-envia]")).to_have_text("")
    expect(revisao.get_by_role("heading", name="Revisar e enviar")).to_be_visible()


@pytest.mark.parametrize("viewport", [CELULAR, DESKTOP], ids=["375", "1280"])
def test_a_conclusao_cabe_na_primeira_tela_e_a_impressao_leva_a_prova(tela, revisao, viewport):
    revisao.set_viewport_size(viewport)
    revisao.get_by_role("button", name="Enviar inscrição").click()
    titulo = revisao.get_by_role("heading", name="Sua inscrição foi enviada", level=1)
    expect(titulo).to_be_in_viewport()
    expect(revisao.get_by_text(Inscricao.objects.get().protocolo).first).to_be_in_viewport()
    expect(revisao.get_by_role("link", name="Baixar comprovante em PDF")).to_be_in_viewport()
    expect(revisao.get_by_role("link", name="Acompanhar minha inscrição")).to_be_in_viewport()
    tela.capturar(revisao, f"conclusao-{viewport['width']}")
    prova = revisao.get_by_role("heading", name="Documentos apresentados")
    expect(prova).to_be_hidden()

    # O navegador avisa a página antes de imprimir, e é aí que o recolhido se abre.
    revisao.emulate_media(media="print")
    revisao.evaluate("window.dispatchEvent(new Event('beforeprint'))")
    expect(prova).to_be_visible()
    expect(revisao.get_by_role("heading", name="Comprovante de inscrição")).to_be_visible()
    expect(titulo).to_be_hidden()
    expect(revisao.get_by_text("Ver dados, documentos e códigos")).to_be_hidden()
    tela.capturar(revisao, f"impressao-{viewport['width']}")
    revisao.emulate_media(media="screen")
    revisao.evaluate("window.dispatchEvent(new Event('afterprint'))")
    expect(prova).to_be_hidden()

    revisao.get_by_text("Ver dados, documentos e códigos de conferência").click()
    expect(prova).to_be_visible()
    with revisao.expect_download() as baixado:
        revisao.get_by_role("link", name="Baixar comprovante em PDF").click()
    assert baixado.value.suggested_filename.startswith("Comprovante INS-")
    assert revisao.evaluate("document.documentElement.scrollWidth") <= viewport["width"]
