"""Nada se perde em "Sua inscrição": escolher já anexa, e o campo se guarda ao sair (275).

`NAVEGADOR_CAPTURAS=<pasta>` grava as telas.
"""

import re
import time

import pytest
from django.core import mail

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao  # noqa: E402
from processo_seletivo.portal import views  # noqa: E402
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


@pytest.fixture
def devagar(monkeypatch):
    """O servidor demora: `time.sleep` num `page.route` pararia o próprio teste, e não a página."""
    chegaram = []

    def ligar(segundos=1.0):
        for nome in ("anexar_documento", "remover_documento"):
            verdadeiro = getattr(views, nome)

            def lento(*args, _verdadeiro=verdadeiro, _nome=nome, **kwargs):
                chegaram.append(_nome)
                time.sleep(segundos)
                return _verdadeiro(*args, **kwargs)

            monkeypatch.setattr(views, nome, lento)
        return chegaram

    return ligar


def sem_rede(pagina):
    pagina.route(re.compile(r"/documentos/[0-9a-f-]+$"), lambda rota: rota.abort())


@pytest.mark.parametrize("viewport", [CELULAR, DESKTOP], ids=["375", "1280"])
def test_escolher_ja_anexa_e_da_para_trocar_e_remover(tela, abrir, viewport):
    pagina = abrir(viewport)
    expect(pagina.get_by_text("O PDF é anexado assim que você o escolhe.")).to_be_visible()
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


def nomes_guardados():
    return sorted(DocumentoSubmetido.objects.values_list("nome_original", flat=True))


def contagem(pagina, feitos, de=2):
    expect(pagina.get_by_text(f"{feitos} de {de} documentos obrigatórios anexados.")).to_be_visible(
        timeout=10_000
    )


def revisar(pagina):
    pagina.get_by_role("button", name="Revisar inscrição").click()


NA_REVISAO = "Revisar e enviar"


def test_dois_de_uma_vez_na_conexao_lenta_chegam_os_dois(tela, abrir, devagar):
    """Escolher o segundo enquanto o primeiro sobe o apagava, sem aviso."""
    pagina = abrir()
    chegaram = devagar()
    escolher(pagina, 0, "a-identidade.pdf")
    escolher(pagina, 1, "b-diploma.pdf")
    expect(pagina.locator(".progresso:visible")).to_have_count(2)
    tela.capturar(pagina, "subindo")
    # O primeiro chegou, e o segundo continua dizendo que está na vez.
    contagem(pagina, 1)
    expect(pagina.locator(".progresso:visible")).to_have_count(1)
    contagem(pagina, 2)
    assert chegaram == ["anexar_documento"] * 2
    assert nomes_guardados() == ["a-identidade.pdf", "b-diploma.pdf"]


def test_trocar_o_arquivo_que_esta_subindo_fica_com_o_ultimo(abrir, devagar):
    pagina = abrir()
    devagar(0.8)
    escolher(pagina, 0, "errado.pdf")
    escolher(pagina, 0, "certo.pdf")
    expect(pagina.get_by_role("link", name="certo.pdf")).to_be_visible(timeout=10_000)
    assert nomes_guardados() == ["certo.pdf"]


def test_remover_e_escolher_outro_em_seguida_fica_com_o_outro(abrir, devagar):
    """Na fila do htmx, o arquivo novo sumia e "Revisar" esperava para sempre."""
    pagina = abrir()
    escolher(pagina, 0, "velho.pdf")
    contagem(pagina, 1)
    devagar(0.8)
    primeiro = pagina.locator("li.requisito").first
    primeiro.get_by_text("Substituir ou remover").click()
    primeiro.get_by_role("button", name="Remover").click()
    primeiro.locator("input[type=file]").set_input_files(
        {"name": "novo.pdf", "mimeType": "application/pdf", "buffer": pdf().read()}
    )
    escolher(pagina, 0, "diploma.pdf")
    contagem(pagina, 2)
    assert nomes_guardados() == ["diploma.pdf", "novo.pdf"]


def test_durante_um_envio_nao_se_remove(abrir, devagar):
    pagina = abrir()
    escolher(pagina, 0, "identidade.pdf")
    contagem(pagina, 1)
    primeiro = pagina.locator("li.requisito").first
    primeiro.get_by_text("Substituir ou remover").click()
    devagar()
    escolher(pagina, 0, "diploma.pdf")
    expect(primeiro.get_by_role("button", name="Remover")).to_be_disabled()
    contagem(pagina, 2)


def test_revisar_espera_os_arquivos_e_segue_sozinho(abrir, devagar):
    pagina = abrir()
    pagina.locator("#telefone").fill(TELEFONE)
    devagar()
    escolher(pagina, 0)
    escolher(pagina, 1)
    revisar(pagina)
    expect(pagina.locator("#espera-do-anexo")).to_contain_text("Terminando de anexar 2 documentos")
    expect(pagina.get_by_role("heading", name=NA_REVISAO)).to_be_visible(timeout=10_000)
    assert DocumentoSubmetido.objects.count() == 2


def test_trocar_a_modalidade_nao_interrompe_o_arquivo_e_revisar_depois_vale(abrir, devagar):
    pagina = abrir()
    pagina.locator("#telefone").fill(TELEFONE)
    devagar()
    escolher(pagina, 0)
    escolher(pagina, 1)
    pagina.locator("#modalidade").select_option(label="Pessoas pretas, pardas e indígenas")
    revisar(pagina)
    expect(pagina.get_by_role("heading", name=NA_REVISAO)).to_be_visible(timeout=10_000)
    assert DocumentoSubmetido.objects.count() == 2
    expect(pagina.get_by_text("Pessoas pretas, pardas e indígenas")).to_be_visible()


def test_sem_internet_o_arquivo_continua_escolhido_e_se_tenta_de_novo(tela, abrir, devagar):
    pagina = abrir()
    sem_rede(pagina)
    escolher(pagina, 0, "a-identidade.pdf")
    expect(pagina.get_by_text("a conexão falhou")).to_be_visible()
    tentar = pagina.get_by_role("button", name="Tentar de novo")
    expect(tentar).to_be_visible()
    tela.capturar(pagina, "sem-internet")
    # Outro documento chega, o bloco volta do servidor, e o que falhou continua dito e escolhido.
    pagina.unroute_all()
    escolher(pagina, 1, "b-diploma.pdf")
    contagem(pagina, 1)
    expect(pagina.get_by_text("a conexão falhou")).to_have_count(1)
    expect(pagina.locator("[data-nome-do-arquivo]").first).to_have_text("a-identidade.pdf")
    devagar(0.5)
    tentar.scroll_into_view_if_needed()
    caixa = tentar.bounding_box()
    for _ in range(2):
        pagina.mouse.click(caixa["x"] + 10, caixa["y"] + 10)
    contagem(pagina, 2)
    expect(pagina.get_by_text("a conexão falhou")).to_have_count(0)
    assert nomes_guardados() == ["a-identidade.pdf", "b-diploma.pdf"]


def test_revisar_com_algo_por_anexar_avisa_e_o_segundo_toque_segue(abrir):
    """A falha já estava na tela: seguir sem dizer nada perdia o arquivo escolhido."""
    pagina = abrir()
    pagina.locator("#telefone").fill(TELEFONE)
    sem_rede(pagina)
    escolher(pagina, 0)
    expect(pagina.get_by_role("button", name="Tentar de novo")).to_be_visible()
    revisar(pagina)
    expect(pagina.locator("#espera-do-anexo")).to_contain_text("Um documento não foi anexado")
    expect(pagina.locator("li.requisito").first).to_be_focused()
    expect(pagina.get_by_role("heading", name="Sua inscrição", level=1)).to_be_visible()
    revisar(pagina)
    expect(pagina.get_by_role("heading", name=NA_REVISAO)).to_be_visible()


def test_a_foto_recusada_diz_o_motivo_e_o_caminho(abrir, devagar):
    """A foto renomeada para .pdf: a que se escolhe como foto vira PDF no aparelho (284)."""
    pagina = abrir()
    pagina.locator("#telefone").fill(TELEFONE)
    devagar(0.6)
    escolher(pagina, 0, "foto.pdf", b"\xff\xd8\xff\xe0" + b"0" * 2000)
    escolher(pagina, 1, "diploma.pdf")
    revisar(pagina)
    expect(pagina.locator("#espera-do-anexo")).to_contain_text(
        "Um documento não foi anexado", timeout=10_000
    )
    contagem(pagina, 1)
    expect(pagina.get_by_text("Este arquivo é uma imagem")).to_be_visible()
    expect(pagina.get_by_text("Como transformar uma foto em PDF")).to_be_visible()
    # O mesmo arquivo de novo daria a mesma recusa.
    expect(pagina.get_by_role("button", name="Tentar de novo")).to_have_count(0)


@pytest.mark.parametrize("continuar", [True, False])
def test_trocar_a_modalidade_com_algo_por_anexar_pergunta(abrir, continuar):
    pagina = abrir()
    sem_rede(pagina)
    escolher(pagina, 0, "identidade.pdf")
    expect(pagina.get_by_role("button", name="Tentar de novo")).to_be_visible()
    perguntas = []

    def responder(dialogo):
        perguntas.append(dialogo.message)
        dialogo.accept() if continuar else dialogo.dismiss()

    pagina.on("dialog", responder)
    antes = pagina.locator("#modalidade").input_value()
    pagina.locator("#modalidade").select_option(label="Pessoas pretas, pardas e indígenas")
    if continuar:
        expect(pagina.get_by_text("Escolha guardada.")).to_be_visible()
    else:
        expect(pagina.locator("#modalidade")).to_have_value(antes)
        expect(pagina.get_by_role("button", name="Tentar de novo")).to_be_visible()
    assert len(perguntas) == 1 and "identidade.pdf" in perguntas[0]


def test_o_arquivo_escolhido_com_a_janela_aberta_durante_a_troca_nao_se_perde(abrir, devagar):
    """A janela de escolher fica aberta enquanto o primeiro chega, e o campo dela sai da página."""
    pagina = abrir()
    devagar(0.5)
    segundo = pagina.locator(PENDENTES).nth(1).locator("input[type=file]").element_handle()
    escolher(pagina, 0, "a-identidade.pdf")
    contagem(pagina, 1)
    assert not segundo.evaluate("c => c.isConnected")
    segundo.evaluate(
        """c => {
          const levar = new DataTransfer();
          levar.items.add(new File(['%PDF-1.4 x'], 'b-diploma.pdf', {type: 'application/pdf'}));
          c.files = levar.files;
          c.dispatchEvent(new Event('change', {bubbles: true}));
        }"""
    )
    expect(pagina.locator("[data-nome-do-arquivo]").last).to_have_text("b-diploma.pdf")
    expect(pagina.locator(".progresso:visible")).to_have_count(1)


def test_o_arquivo_certo_apaga_a_falha_do_errado(abrir, devagar):
    """ "Tentar de novo" com o errado substituía o certo, já anexado."""
    pagina = abrir()
    pagina.locator("#telefone").fill(TELEFONE)
    devagar(0.6)
    escolher(pagina, 0, "foto.pdf", b"\xff\xd8\xff\xe0" + b"0" * 2000)
    escolher(pagina, 0, "certo.pdf")
    contagem(pagina, 1)
    expect(pagina.get_by_text("Este arquivo é uma imagem")).to_have_count(0)
    revisar(pagina)
    expect(pagina.get_by_role("heading", name=NA_REVISAO)).to_be_visible(timeout=10_000)


def test_escolher_de_novo_o_mesmo_arquivo_depois_da_falha_tenta_de_novo(abrir):
    """O campo guardava o arquivo, e escolher o mesmo não avisava ninguém."""
    pagina = abrir()
    sem_rede(pagina)
    escolher(pagina, 0, "identidade.pdf")
    expect(pagina.get_by_role("button", name="Tentar de novo")).to_be_visible()
    campo = pagina.locator(PENDENTES).first.locator("input[type=file]")
    assert campo.evaluate("c => c.files.length") == 0
    pagina.unroute_all()
    escolher(pagina, 0, "identidade.pdf")
    contagem(pagina, 1)


def test_a_conexao_que_pendura_nao_prende_ninguem(abrir):
    pagina = abrir()
    pagina.clock.install()
    pagina.locator("#telefone").fill(TELEFONE)
    presos = []
    pagina.route(re.compile(r"/documentos/[0-9a-f-]+$"), lambda rota: presos.append(rota))
    escolher(pagina, 0)
    revisar(pagina)
    expect(pagina.locator("#espera-do-anexo")).to_contain_text("Terminando de anexar 1 documento")
    pagina.clock.run_for(61_000)
    expect(pagina.get_by_text("a conexão falhou")).to_be_visible()
    pagina.clock.run_for(1_000)
    expect(pagina.locator("#espera-do-anexo")).to_contain_text("Um documento não foi anexado")


def test_apagar_o_telefone_durante_a_espera_nao_solta_a_pagina(abrir, devagar):
    pagina = abrir()
    pagina.locator("#telefone").fill(TELEFONE)
    devagar(1.0)
    escolher(pagina, 0)
    revisar(pagina)
    pagina.locator("#telefone").fill("")
    contagem(pagina, 1)
    expect(pagina.get_by_role("heading", name="Sua inscrição", level=1)).to_be_visible()
    pagina.locator("#telefone").fill(TELEFONE)
    escolher(pagina, 0)
    revisar(pagina)
    expect(pagina.locator("#espera-do-anexo")).to_contain_text("Terminando de anexar 1 documento")
    expect(pagina.get_by_role("heading", name=NA_REVISAO)).to_be_visible(timeout=10_000)
    assert DocumentoSubmetido.objects.count() == 2


def test_quem_abriu_outro_documento_continua_nele(abrir, devagar):
    pagina = abrir()
    escolher(pagina, 0)
    contagem(pagina, 1)
    devagar(0.8)
    escolher(pagina, 0)
    resumo = pagina.locator("li.requisito").first.locator("summary")
    resumo.click()
    contagem(pagina, 2)
    expect(pagina.locator("li.requisito").first.locator("details")).to_have_attribute("open", "")
    expect(pagina.locator("li.requisito").first.locator("summary")).to_be_focused()


def test_recarregar_no_meio_pergunta_e_nao_deixa_meio_arquivo(abrir, devagar):
    pagina = abrir()
    devagar(2.0)
    pagina.locator("h1").click()
    escolher(pagina, 0)
    expect(pagina.locator(".progresso:visible")).to_have_count(1)
    avisos = []
    pagina.on("dialog", lambda d: (avisos.append(d.type), d.accept()))
    pagina.reload()
    assert avisos == ["beforeunload"], "sair no meio pergunta antes"
    for documento in DocumentoSubmetido.objects.all():
        assert documento.tamanho == len(pdf().read())


def test_a_lista_mostra_o_documento_que_outra_aba_passou_a_exigir(abrir):
    """A contagem dizia 2 de 3, e o terceiro não aparecia na lista."""
    uma, outra = abrir(), abrir()
    with outra.expect_navigation():
        outra.locator("#modalidade").select_option(label="Pessoas pretas, pardas e indígenas")
    escolher(uma, 0)
    contagem(uma, 1, de=3)
    expect(uma.locator("li.requisito")).to_have_count(3)


def test_o_teclado_continua_no_documento_e_nao_rouba_o_foco_de_quem_saiu(abrir, devagar):
    pagina = abrir()
    pagina.locator(PENDENTES).first.locator("input[type=file]").focus()
    escolher(pagina, 0)
    contagem(pagina, 1)
    expect(pagina.locator("li.requisito").first).to_be_focused()
    devagar(0.8)
    escolher(pagina, 0)
    pagina.locator("#telefone").focus()
    contagem(pagina, 2)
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


@pytest.mark.parametrize(
    "digitado,dito",
    [
        ("27999", "o telefone está incompleto"),
        # Celular com um dígito a menos tem o tamanho de um fixo.
        ("2799999000", "confira se falta um número"),
        # DDD que não existe: o tamanho está certo, e quem recusa é o servidor.
        ("00999990000", "Confira o telefone, com o DDD."),
    ],
)
def test_o_telefone_que_nao_se_guarda_a_tela_diz(abrir, digitado, dito):
    pagina = abrir()
    pagina.locator("#telefone").press_sequentially(digitado)
    pagina.locator("#telefone").blur()
    expect(pagina.locator(".estado-do-campo")).to_contain_text(dito)
    assert Inscricao.objects.get().telefone == ""


def test_o_pedido_atrasado_nao_vence_o_mais_novo(abrir, monkeypatch):
    """Sai do campo na rede lenta, corrige o número e troca de aplicativo: dois pedidos no ar."""
    pagina = abrir()
    presos = []
    pagina.route(re.compile("/campos$"), lambda rota: presos.append(rota))
    telefone = pagina.locator("#telefone")
    telefone.fill("(27) 99999-0000")
    telefone.blur()
    telefone.fill("(27) 98888-1111")
    pagina.evaluate(
        """() => {
          Object.defineProperty(document, 'visibilityState', {value: 'hidden'});
          document.dispatchEvent(new Event('visibilitychange'));
        }"""
    )
    pagina.wait_for_timeout(200)
    assert len(presos) == 2
    for rota in reversed(presos):
        with pagina.expect_response(re.compile("/campos$")):
            rota.continue_()
    assert Inscricao.objects.get().telefone == "(27) 98888-1111"


def test_revisar_vence_o_pedido_que_ficou_lento_no_servidor(abrir, monkeypatch):
    """A revisão mostrava o número novo, e o antigo, atrasado, ficava no banco."""
    pagina = abrir()
    verdadeiro = views.guardar_os_campos

    def lento(**kwargs):
        time.sleep(1.2)
        return verdadeiro(**kwargs)

    monkeypatch.setattr(views, "guardar_os_campos", lento)
    telefone = pagina.locator("#telefone")
    telefone.fill("(27) 99999-0000")
    with pagina.expect_request(re.compile("/campos$")):
        telefone.blur()
    telefone.fill("(27) 98888-1111")
    revisar(pagina)
    expect(pagina.get_by_role("heading", name=NA_REVISAO)).to_be_visible(timeout=10_000)
    time.sleep(1.5)
    assert Inscricao.objects.get().telefone == "(27) 98888-1111"


def test_sair_logo_depois_de_digitar_sai_de_verdade(abrir, tela, monkeypatch):
    """O pedido de guardar, ainda em curso, regravava a sessão com a conta dentro."""
    pagina = abrir(DESKTOP)
    endereco = pagina.url
    verdadeiro = views.guardar_os_campos

    def lento(**kwargs):
        time.sleep(0.6)
        return verdadeiro(**kwargs)

    monkeypatch.setattr(views, "guardar_os_campos", lento)
    pagina.locator("#telefone").fill(TELEFONE)
    with pagina.expect_request(re.compile("/campos$")):
        pagina.get_by_role("button", name="Sair").click()
    pagina.wait_for_load_state()
    time.sleep(1.0)
    pagina.goto(endereco)
    expect(pagina.get_by_role("heading", name="Sua inscrição", level=1)).to_have_count(0)


def test_o_aviso_nao_empurra_o_botao_de_quem_ja_vai_toca_lo(abrir):
    """O clique se perdia: a página descia entre apertar e soltar o mouse."""
    pagina = abrir(DESKTOP)
    botao = pagina.get_by_role("button", name="Revisar inscrição")
    antes = botao.bounding_box()["y"]
    pagina.locator("#telefone").press_sequentially("27999990000")
    pagina.locator("#telefone").blur()
    expect(pagina.locator(".estado-do-campo")).to_have_text("Guardado.")
    assert botao.bounding_box()["y"] == antes


def test_com_sinal_ruim_se_tenta_de_novo_sozinho(abrir):
    """Sem ficar de todo sem rede, o aparelho não avisa que ela voltou."""
    pagina = abrir()
    pagina.route(re.compile("/campos$"), lambda rota: rota.abort())
    pagina.locator("#telefone").press_sequentially("27999990000")
    pagina.locator("#telefone").blur()
    expect(pagina.locator(".estado-do-campo")).to_contain_text("sem internet")
    pagina.unroute_all()
    expect(pagina.locator(".estado-do-campo")).to_have_text("Guardado.", timeout=9_000)
    assert Inscricao.objects.get().telefone == TELEFONE


def test_ao_trocar_de_aplicativo_o_pedido_sobrevive_a_pagina(abrir):
    pagina = abrir()
    pagina.evaluate(
        """() => {
          window.pedidos = [];
          const de = window.fetch;
          window.fetch = (url, com) => {
            window.pedidos.push([com.keepalive, [...com.body.keys()].sort().join()]);
            return de(url, com);
          };
        }"""
    )
    pagina.locator("#telefone").press_sequentially("27999990000")
    with pagina.expect_response(re.compile("/campos$")):
        pagina.evaluate(
            """() => {
              Object.defineProperty(document, 'visibilityState', {value: 'hidden'});
              document.dispatchEvent(new Event('visibilitychange'));
            }"""
        )
    # Só o campo que mudou: o formulário inteiro devolveria o que outra aba já trocou.
    assert pagina.evaluate("window.pedidos") == [
        [True, "antes-telefone,csrfmiddlewaretoken,telefone"]
    ]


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


def chegando_devagar(pagina, arquivo):
    """Recarrega com `arquivo` preso no caminho: a página aparece, e o script ainda não rodou."""
    presos = []
    pagina.route(re.compile(arquivo), lambda rota: presos.append(rota))
    pagina.reload(wait_until="commit")
    expect(pagina.get_by_role("button", name="Revisar inscrição")).to_be_visible()
    pagina.wait_for_function("document.readyState === 'interactive'")
    return lambda: [rota.continue_() for rota in presos]


def test_o_arquivo_escolhido_antes_de_o_script_chegar_tambem_e_anexado(abrir):
    pagina = abrir()
    chegar = chegando_devagar(pagina, r"/anexar\.[^/]*js")
    escolher(pagina, 0, "identidade.pdf")
    escolher(pagina, 1, "diploma.pdf")
    chegar()
    contagem(pagina, 2)
    assert nomes_guardados() == ["diploma.pdf", "identidade.pdf"]


def test_o_telefone_digitado_antes_de_o_script_chegar_tambem_se_guarda(abrir):
    pagina = abrir()
    chegar = chegando_devagar(pagina, r"/guardar\.[^/]*js")
    pagina.locator("#telefone").press_sequentially("27999990000")
    pagina.locator("#telefone").blur()
    chegar()
    expect(pagina.locator(".estado-do-campo")).to_have_text("Guardado.")
    assert Inscricao.objects.get().telefone == TELEFONE


def test_sem_script_o_botao_anexa(abrir, tela, selecao):
    abrir()
    pagina = tela._nova(CELULAR, java_script_enabled=False)
    cookies = [c for c in tela._contextos[0].cookies() if c["name"] == "sessionid"]
    pagina.context.add_cookies(cookies)
    pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{Inscricao.objects.get().pk}/")
    escolher(pagina, 0, "identidade.pdf")
    pagina.get_by_role("button", name="Anexar").first.click()
    expect(pagina.get_by_role("link", name="identidade.pdf")).to_be_visible()
