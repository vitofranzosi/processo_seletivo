"""Os dados que o Edital exige se guardam ao sair do campo, e nada os perde (280).

`NAVEGADOR_CAPTURAS=<pasta>` grava as telas.
"""

import re
from datetime import timedelta

import pytest
from django.utils import timezone

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.inscricoes.models import Inscricao, ValorDeFato  # noqa: E402
from tests.fixtures.edital import identificador  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa  # noqa: E402
from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
MESES, QUANDO = str(identificador(950, 1)), str(identificador(950, 2))


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual._capturas or atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.fixture
def abrir(tela, raiz_de_arquivos, api_client, manager_headers, process_payload):
    """Uma vaga que exige meses de experiência e uma data, com a inscrição de alguém aberta."""
    rascunho = rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1))
    rascunho["documentRequirements"] = []
    rascunho["profiles"][0]["declaredFacts"] = [
        {"id": MESES, "code": "MESES", "label": "Experiência docente, em meses", "type": "INTEIRO"},
        {"id": QUANDO, "code": "QUANDO", "label": "Data da conclusão do curso", "type": "DATA"},
    ]
    edital = publicar_selecao(api_client, manager_headers, process_payload, rascunho=rascunho)
    pessoa = Pessoa(edital).ate_abrir()

    def nova_aba(viewport=CELULAR, **opcoes):
        pagina = tela._nova(viewport, **opcoes)
        cookie = pessoa.client.cookies["sessionid"].value
        pagina.context.add_cookies(
            [{"name": "sessionid", "value": cookie, "url": tela.servidor.url}]
        )
        pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{Inscricao.objects.get().pk}/")
        return pagina

    return nova_aba


def meses(pagina):
    return pagina.get_by_label("Experiência docente, em meses")


def quando(pagina):
    return pagina.get_by_label("Data da conclusão do curso")


def responder(pagina, campo, valor):
    campo.fill(valor)
    campo.blur()
    expect(campo.locator("xpath=..").get_by_text("Guardado.")).to_be_visible()


@pytest.mark.parametrize("viewport", [CELULAR, DESKTOP], ids=["375", "1280"])
def test_de_sua_inscricao_ao_envio_sem_perder_nada(tela, abrir, viewport):
    pagina = abrir(viewport)
    responder(pagina, meses(pagina), "30")
    responder(pagina, quando(pagina), "2020-12-15")
    pagina.reload()
    expect(meses(pagina)).to_have_value("30")
    expect(quando(pagina)).to_have_value("2020-12-15")

    with pagina.expect_navigation():
        pagina.get_by_role("radio", name=re.compile("Ampla concorrência")).check()
    expect(meses(pagina)).to_have_value("30")
    pagina.get_by_label("Telefone").fill("27999990000")
    tela.capturar(pagina, "inscricao")
    pagina.get_by_role("button", name="Revisar inscrição").click()

    dados = pagina.locator("section[aria-labelledby=fatos-exigidos]")
    expect(dados).to_contain_text("30")
    expect(dados).to_contain_text("15/12/2020")
    tela.capturar(pagina, "revisao")
    dados.get_by_role("link", name="Editar").click()
    expect(pagina.get_by_role("heading", name="Dados que o Edital pede")).to_be_in_viewport()
    responder(pagina, meses(pagina), "36")
    pagina.get_by_role("button", name="Revisar inscrição").click()
    pagina.locator("#veracidade").check()
    pagina.locator("#ciencia").check()
    pagina.get_by_role("button", name="Enviar inscrição").click()
    pagina.wait_for_url(re.compile(r"/comprovante(#|$)"))

    assert ValorDeFato.objects.get(fato_id=MESES).valor_inteiro == 36
    assert pagina.evaluate("document.documentElement.scrollWidth") <= viewport["width"]


def test_sem_internet_a_tela_diz_e_guarda_quando_ela_volta(abrir):
    pagina = abrir()
    pagina.context.set_offline(True)
    meses(pagina).fill("30")
    meses(pagina).blur()
    expect(pagina.get_by_text("Ainda não foi guardado: sem internet.").first).to_be_visible()

    pagina.context.set_offline(False)

    expect(meses(pagina).locator("xpath=..").get_by_text("Guardado.")).to_be_visible(timeout=15_000)
    assert Inscricao.objects.get().fatos_do_rascunho[MESES]["valor"] == "30"


def test_o_que_nao_serve_a_tela_diz_e_nao_guarda(abrir):
    pagina = abrir()
    responder(pagina, meses(pagina), "30")
    for errado in ("-5", ""):
        meses(pagina).fill(errado)
        meses(pagina).blur()
        expect(meses(pagina).locator("xpath=..").get_by_text("Ainda não guardado")).to_be_visible()

    pagina.reload()

    expect(meses(pagina)).to_have_value("30")


def test_trocar_de_aplicativo_com_o_campo_aberto_guarda(abrir):
    pagina = abrir()
    meses(pagina).press_sequentially("48")

    pagina.evaluate(
        """() => {
          Object.defineProperty(document, "visibilityState", {
            value: "hidden", configurable: true,
          });
          document.dispatchEvent(new Event("visibilitychange"));
        }"""
    )

    expect(meses(pagina).locator("xpath=..").get_by_text("Guardado.")).to_be_visible()
    assert Inscricao.objects.get().fatos_do_rascunho[MESES]["valor"] == "48"


def test_duas_abas_cada_uma_guarda_so_o_que_mudou_nela(abrir):
    uma, outra = abrir(), abrir()
    responder(uma, meses(uma), "30")
    responder(outra, quando(outra), "2020-12-15")

    uma.reload()

    expect(meses(uma)).to_have_value("30")
    expect(quando(uma)).to_have_value("2020-12-15")


def test_a_aba_antiga_que_so_troca_a_concorrencia_nao_desfaz_o_dado_da_outra(abrir):
    uma = abrir()
    responder(uma, meses(uma), "10")
    outra = abrir()
    responder(outra, meses(outra), "20")

    with uma.expect_navigation():
        uma.get_by_role("radio", name=re.compile("Ampla concorrência")).check()

    expect(meses(uma)).to_have_value("20")
    assert Inscricao.objects.get().fatos_do_rascunho[MESES]["valor"] == "20"


def test_voltar_ao_primeiro_valor_depois_de_guardar_outro_vale(abrir):
    pagina = abrir()
    responder(pagina, meses(pagina), "10")
    pagina.reload()
    responder(pagina, meses(pagina), "30")
    pagina.route(re.compile("campos"), lambda rota: rota.abort())
    meses(pagina).fill("10")
    meses(pagina).blur()

    with pagina.expect_navigation():
        pagina.get_by_role("radio", name=re.compile("Ampla concorrência")).check()

    assert Inscricao.objects.get().fatos_do_rascunho[MESES]["valor"] == "10"


def test_corrigir_um_dado_ja_guardado_manda_um_pedido_so(abrir):
    """A tela diz ao servidor o valor que recebeu dele: sem isso, o pedido pareceria atrasado."""
    pagina = abrir()
    responder(pagina, meses(pagina), "30")
    pagina.reload()
    pedidos = []
    pagina.on("request", lambda p: pedidos.append(p.url) if p.method == "POST" else None)

    responder(pagina, meses(pagina), "36")

    pagina.wait_for_timeout(300)
    assert len(pedidos) == 1
    assert Inscricao.objects.get().fatos_do_rascunho[MESES]["valor"] == "36"


def test_o_que_se_responde_antes_de_o_script_chegar_tambem_se_guarda(abrir):
    """Na conexão lenta, a página aceita a resposta antes de `guardar.js` rodar (275)."""
    pagina = abrir()
    pagina.route(re.compile(r"/guardar\.js"), lambda rota: rota.abort())
    pagina.reload()
    meses(pagina).fill("30")
    quando(pagina).focus()
    pagina.unroute(re.compile(r"/guardar\.js"))

    pagina.add_script_tag(url=pagina.locator('script[src*="/guardar.js"]').get_attribute("src"))

    expect(meses(pagina).locator("xpath=..").get_by_text("Guardado.")).to_be_visible()
    assert Inscricao.objects.get().fatos_do_rascunho[MESES]["valor"] == "30"
