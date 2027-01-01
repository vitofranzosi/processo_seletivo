"""Do clique na vaga à inscrição aberta, de quem já tem cadastro e está desconectado (274).

`NAVEGADOR_CAPTURAS=<pasta>` grava os passos.
"""

import re

import pytest
from django.core import mail

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.identidade.models import DesafioDeAcesso  # noqa: E402
from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from tests.fixtures.candidato import PERFIL_DOCENTE  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


def ate_o_codigo(tela, edital, viewport):
    pessoa = Pessoa(edital).entrar().completar_dados()
    # O código da preparação foi há segundos, e a espera de reenvio barraria o da tela.
    DesafioDeAcesso.objects.all().delete()
    pagina = tela._nova(viewport)
    pagina.goto(f"{tela.servidor.url}/selecoes/{edital.id}/")
    pagina.locator(f'form[action$="/vagas/{PERFIL_DOCENTE}/inscrever"] button').click()
    mail.outbox.clear()
    pagina.get_by_label("Seu e-mail").fill(pessoa.email)
    pagina.get_by_role("button", name="Receber código de acesso").click()
    pagina.wait_for_url("**/acesso/codigo")
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    return pagina, codigo


@pytest.mark.parametrize("viewport", [CELULAR, DESKTOP], ids=["375", "1280"])
def test_do_codigo_a_inscricao_sem_voltar_a_vaga(tela, selecao, viewport):
    pagina, codigo = ate_o_codigo(tela, selecao, viewport)
    botao = pagina.get_by_role("button", name="Confirmar código e continuar a inscrição")
    expect(botao).to_have_accessible_description(re.compile("Ela ainda não será enviada"))
    # Procurou o código noutro aplicativo, e o celular recarregou a página.
    pagina.reload()
    pagina.get_by_label("Código de seis dígitos").fill(codigo)
    botao.scroll_into_view_if_needed()
    expect(pagina.locator("#o-que-abre")).to_be_in_viewport()
    expect(pagina.get_by_label("Código de seis dígitos")).to_be_in_viewport()
    assert pagina.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )
    tela.capturar(pagina, "codigo")
    assert not Inscricao.objects.exists()

    botao.click()

    expect(pagina.get_by_role("heading", name="Sua inscrição", level=1)).to_be_visible()
    expect(pagina.get_by_text("Sua inscrição está aberta.")).to_be_visible()
    expect(pagina.get_by_text("A inscrição ainda não foi enviada.")).to_be_visible()
    tela.capturar(pagina, "inscricao-aberta")
    assert Inscricao.objects.count() == 1


def test_o_toque_duplo_na_conexao_lenta_manda_um_pedido_so(tela, selecao):
    """Dois pedidos trocavam a sessão no meio, e a pessoa terminava fora da conta."""
    pagina, codigo = ate_o_codigo(tela, selecao, CELULAR)
    pagina.get_by_label("Código de seis dígitos").fill(codigo)
    botao = pagina.get_by_role("button", name="Confirmar código e continuar a inscrição")
    botao.scroll_into_view_if_needed()
    caixa = botao.bounding_box()
    onde = caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2
    pedidos = []
    pagina.on("request", lambda p: pedidos.append(p.url) if p.method == "POST" else None)
    lenta = pagina.context.new_cdp_session(pagina)
    lenta.send("Network.enable")
    lenta.send(
        "Network.emulateNetworkConditions",
        {"offline": False, "latency": 400, "downloadThroughput": -1, "uploadThroughput": -1},
    )
    # `dblclick` gera um pedido só: os dois toques são separados, como os de um dedo.
    pagina.mouse.click(*onde)
    pagina.wait_for_timeout(200)
    pagina.mouse.click(*onde)
    expect(pagina.get_by_role("heading", name="Sua inscrição", level=1)).to_be_visible()
    assert len(pedidos) == 1
    assert Inscricao.objects.count() == 1
