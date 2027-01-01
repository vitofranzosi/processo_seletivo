"""Nada se perde em "Sua inscrição": escolher já anexa, e o campo se guarda ao sair (275).

`NAVEGADOR_CAPTURAS=<pasta>` grava as telas.
"""

import re
import time

import pytest
from django.core import mail

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao  # noqa: E402
from tests.fixtures.candidato import pdf  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
PENDENTES = "#documentos form[data-envio]:not(details form)"
TELEFONE = "(27) 99999-0000"


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    # A fotografia do Playwright deixa `style` nos campos, e o htmx o copia ao trocar o item: com
    # `NAVEGADOR_CAPTURAS`, a violação é dela.
    assert atual._capturas or atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.fixture
def abrir(tela, selecao):
    """Abre a inscrição de uma pessoa, com dois documentos a anexar."""
    pessoa = Pessoa(selecao).ate_abrir()
    mail.outbox.clear()

    def nova_aba(viewport=CELULAR, **opcoes):
        pagina = tela._nova(viewport, **opcoes)
        cookie = pessoa.client.cookies["sessionid"].value
        pagina.context.add_cookies(
            [{"name": "sessionid", "value": cookie, "url": tela.servidor.url}]
        )
        pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{Inscricao.objects.get().pk}/")
        with pagina.expect_navigation():
            pagina.locator("#modalidade").select_option(label="Ampla concorrência")
        return pagina

    return nova_aba


def escolher(pagina, n, nome="documento.pdf", corpo=None, tipo="application/pdf"):
    pagina.locator(PENDENTES).nth(n).locator("input[type=file]").set_input_files(
        {"name": nome, "mimeType": tipo, "buffer": corpo or pdf().read()}
    )


def devagar(pagina, segundos=1.2):
    """A conexão lenta: cada documento demora a chegar ao servidor."""
    chegaram = []

    def segurar(rota):
        chegaram.append(rota.request.url)
        time.sleep(segundos)
        rota.continue_()

    pagina.route(re.compile(r"/documentos/[0-9a-f-]+$"), segurar)
    return chegaram


def sem_rede(pagina):
    pagina.route(re.compile(r"/documentos/[0-9a-f-]+$"), lambda rota: rota.abort())


@pytest.mark.parametrize("viewport", [CELULAR, DESKTOP], ids=["375", "1280"])
def test_escolher_ja_anexa_e_da_para_trocar_e_remover(tela, abrir, viewport):
    pagina = abrir(viewport)
    expect(pagina.get_by_text("O arquivo é anexado assim que você o escolhe.")).to_be_visible()
    expect(pagina.get_by_role("button", name="Anexar")).to_have_count(0)
    tela.capturar(pagina, "pendentes")
    escolher(pagina, 0, "identidade.pdf")
    expect(pagina.locator(PENDENTES)).to_have_count(1)
    expect(pagina.get_by_text("1 de 2 documentos obrigatórios anexados.")).to_be_visible()
    expect(pagina.get_by_role("link", name="identidade.pdf")).to_be_visible()
    escolher(pagina, 0, "diploma.pdf")
    expect(pagina.get_by_text("2 de 2 documentos obrigatórios anexados.")).to_be_visible()
    expect(pagina.locator("#resumo-documentos")).to_contain_text("estão anexados")
    tela.capturar(pagina, "anexados")

    primeiro = pagina.locator("li.requisito").first
    primeiro.get_by_text("Substituir ou remover").click()
    primeiro.locator("input[type=file]").set_input_files(
        {"name": "identidade-nova.pdf", "mimeType": "application/pdf", "buffer": pdf().read()}
    )
    expect(pagina.get_by_role("link", name="identidade-nova.pdf")).to_be_visible()
    primeiro.get_by_text("Substituir ou remover").click()
    primeiro.get_by_role("button", name="Remover").click()
    expect(pagina.get_by_text("1 de 2 documentos obrigatórios anexados.")).to_be_visible()
    assert DocumentoSubmetido.objects.get().nome_original == "diploma.pdf"
    assert pagina.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )


def test_dois_de_uma_vez_na_conexao_lenta_chegam_os_dois(tela, abrir):
    """Escolher o segundo enquanto o primeiro sobe o apagava, sem aviso."""
    pagina = abrir()
    chegaram = devagar(pagina)
    escolher(pagina, 0, "identidade.pdf")
    escolher(pagina, 1, "diploma.pdf")
    expect(pagina.locator(".progresso:visible")).to_have_count(2)
    tela.capturar(pagina, "subindo")
    expect(pagina.get_by_text("2 de 2 documentos obrigatórios anexados.")).to_be_visible()
    assert len(chegaram) == 2
    nomes = set(DocumentoSubmetido.objects.values_list("nome_original", flat=True))
    assert nomes == {"identidade.pdf", "diploma.pdf"}


def test_revisar_espera_os_arquivos_e_segue_sozinho(tela, abrir):
    pagina = abrir()
    pagina.locator("#telefone").fill(TELEFONE)
    devagar(pagina)
    escolher(pagina, 0)
    escolher(pagina, 1)
    pagina.get_by_role("button", name="Revisar inscrição").click()
    expect(pagina.locator("#espera-do-anexo")).to_contain_text("Terminando de anexar 2 documentos")
    expect(pagina.get_by_role("heading", name="Revisar e enviar")).to_be_visible()
    assert DocumentoSubmetido.objects.count() == 2


def test_trocar_a_modalidade_nao_interrompe_o_arquivo(abrir):
    pagina = abrir()
    devagar(pagina)
    escolher(pagina, 0)
    with pagina.expect_navigation():
        pagina.locator("#modalidade").select_option(label="Pessoas pretas, pardas e indígenas")
    expect(pagina.get_by_text("1 de 3 documentos obrigatórios anexados.")).to_be_visible()


def test_sem_internet_o_arquivo_continua_escolhido_e_se_tenta_de_novo(tela, abrir):
    pagina = abrir()
    pagina.locator("#telefone").fill(TELEFONE)
    sem_rede(pagina)
    escolher(pagina, 0, "identidade.pdf")
    expect(pagina.get_by_text("a conexão falhou")).to_be_visible()
    expect(pagina.locator("[data-nome-do-arquivo]").first).to_have_text("identidade.pdf")
    tentar = pagina.get_by_role("button", name="Tentar de novo")
    expect(tentar).to_be_visible()
    tela.capturar(pagina, "sem-internet")
    pagina.unroute_all()
    tentar.click()
    expect(pagina.get_by_text("1 de 2 documentos obrigatórios anexados.")).to_be_visible()


def test_revisar_com_arquivo_que_falhou_fica_e_mostra_qual(abrir):
    pagina = abrir()
    pagina.locator("#telefone").fill(TELEFONE)
    devagar(pagina, 0.8)
    escolher(pagina, 0, "foto.jpg", b"\xff\xd8\xff\xe0" + b"0" * 2000, "image/jpeg")
    pagina.get_by_role("button", name="Revisar inscrição").click()
    expect(pagina.locator("#espera-do-anexo")).to_contain_text("Um documento não foi anexado")
    expect(pagina.get_by_text("Este arquivo é uma imagem")).to_be_visible()
    expect(pagina.get_by_role("heading", name="Sua inscrição", level=1)).to_be_visible()


def test_recarregar_no_meio_nao_deixa_meio_arquivo(abrir):
    pagina = abrir()
    devagar(pagina, 1.5)
    escolher(pagina, 0)
    expect(pagina.locator(".progresso:visible")).to_have_count(1)
    avisos = []
    pagina.on("dialog", lambda d: (avisos.append(d.type), d.accept()))
    pagina.evaluate("document.body.click()")
    pagina.locator("h1").click()
    pagina.reload()
    assert avisos == ["beforeunload"], "sair no meio pergunta antes"
    assert DocumentoSubmetido.objects.count() <= 1
    for documento in DocumentoSubmetido.objects.all():
        assert documento.tamanho == len(pdf().read())


def test_o_teclado_continua_no_documento_e_nao_rouba_o_foco_de_quem_saiu(abrir):
    pagina = abrir()
    pagina.locator(PENDENTES).first.locator("input[type=file]").focus()
    escolher(pagina, 0)
    expect(pagina.locator(PENDENTES)).to_have_count(1)
    expect(pagina.locator("li.requisito").first).to_be_focused()
    devagar(pagina, 0.8)
    escolher(pagina, 0)
    pagina.locator("#telefone").focus()
    expect(pagina.get_by_text("2 de 2 documentos obrigatórios anexados.")).to_be_visible()
    expect(pagina.locator("#telefone")).to_be_focused()


def test_o_telefone_sobrevive_a_recarga(tela, abrir):
    pagina = abrir()
    telefone = pagina.locator("#telefone")
    telefone.press_sequentially("27999990000")
    escolher(pagina, 0)
    telefone.blur()
    expect(pagina.locator(".estado-do-campo")).to_have_text("Guardado.")
    tela.capturar(pagina, "guardado")
    pagina.reload()
    expect(pagina.locator("#telefone")).to_have_value(TELEFONE)


def test_trocar_de_aplicativo_com_o_campo_aberto_guarda(abrir):
    """Sem sair do campo não há `change`: é a ida ao outro aplicativo que guarda."""
    pagina = abrir()
    pagina.locator("#telefone").press_sequentially("27999990000")
    with pagina.expect_response(re.compile("/campos$")):
        pagina.evaluate(
            """() => {
              Object.defineProperty(document, 'visibilityState', {value: 'hidden'});
              document.dispatchEvent(new Event('visibilitychange'));
            }"""
        )
    pagina.reload()
    expect(pagina.locator("#telefone")).to_have_value(TELEFONE)


def test_telefone_pela_metade_nao_se_guarda_nem_acusa(abrir):
    pagina = abrir()
    pagina.locator("#telefone").press_sequentially("27999")
    pagina.locator("#telefone").blur()
    pagina.wait_for_timeout(300)
    assert Inscricao.objects.get().telefone == ""


def test_sem_internet_o_telefone_espera_ela_voltar(abrir):
    pagina = abrir()
    pagina.context.set_offline(True)
    pagina.locator("#telefone").press_sequentially("27999990000")
    pagina.locator("#telefone").blur()
    expect(pagina.locator(".estado-do-campo")).to_contain_text("sem internet")
    pagina.context.set_offline(False)
    expect(pagina.locator(".estado-do-campo")).to_have_text("Guardado.")
    assert Inscricao.objects.get().telefone == TELEFONE


def test_duas_abas_uma_nao_desfaz_a_outra(abrir):
    uma, outra = abrir(), abrir()
    uma.locator("#telefone").press_sequentially("27999990000")
    uma.locator("#telefone").blur()
    expect(uma.locator(".estado-do-campo")).to_have_text("Guardado.")
    escolher(uma, 0, "identidade.pdf")
    expect(uma.locator(PENDENTES)).to_have_count(1)
    # A outra foi aberta antes: não sabe do telefone nem do documento.
    escolher(outra, 1, "diploma.pdf")
    expect(outra.get_by_text("2 de 2 documentos obrigatórios anexados.")).to_be_visible()
    assert Inscricao.objects.get().telefone == TELEFONE
    assert DocumentoSubmetido.objects.count() == 2


def test_sem_script_o_botao_anexa(abrir, tela, selecao):
    abrir()
    pagina = tela._nova(CELULAR, java_script_enabled=False)
    cookies = [c for c in tela._contextos[0].cookies() if c["name"] == "sessionid"]
    pagina.context.add_cookies(cookies)
    pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{Inscricao.objects.get().pk}/")
    escolher(pagina, 0, "identidade.pdf")
    pagina.get_by_role("button", name="Anexar").first.click()
    expect(pagina.get_by_role("link", name="identidade.pdf")).to_be_visible()
