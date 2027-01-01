"""A foto do documento vira PDF no aparelho, e a pessoa a confere antes de anexar (284).

As fotos são desenhadas pelo próprio navegador: um papel fictício sobre uma mesa.
`NAVEGADOR_CAPTURAS=<pasta>` grava as telas.
"""

import base64
import hashlib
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
TOQUE = {"has_touch": True, "is_mobile": True}
PERGUNTA = "O documento está inteiro"
# A marca da câmera: o lugar da foto (GPS) e, na deitada, "gire 90 graus" (orientação 6).
EXIF = bytes.fromhex("ffe100224578696600004d4d002a00000008000101120003000000010006000000000000")

DESENHAR = """async ([largura, altura, texto]) => {
  const t = document.createElement('canvas'); t.width = largura; t.height = altura;
  const p = t.getContext('2d');
  p.fillStyle = '#6b5a48'; p.fillRect(0, 0, largura, altura);
  p.fillStyle = '#f6f4ee'; p.fillRect(largura * .08, altura * .06, largura * .84, altura * .88);
  p.fillStyle = '#1a1a1a'; p.font = `bold ${largura / 18}px serif`;
  p.fillText(texto, largura * .15, altura * .16);
  p.font = `${largura / 45}px serif`;
  for (let i = 0; i < 24; i++) {
    p.fillText(`Linha ${i + 1} de um papel de teste`, largura * .15, altura * (.24 + i * .026));
  }
  return t.toDataURL('image/jpeg', .9).split(',')[1];
}"""


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual._capturas or atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.fixture
def abrir(tela, selecao):
    """A inscrição de uma pessoa, com dois documentos a anexar."""
    pessoa = Pessoa(selecao).ate_abrir()
    mail.outbox.clear()

    def nova(viewport=CELULAR, **opcoes):
        pagina = tela._nova(viewport, **(opcoes or TOQUE))
        cookie = pessoa.client.cookies["sessionid"].value
        pagina.context.add_cookies(
            [{"name": "sessionid", "value": cookie, "url": tela.servidor.url}]
        )
        pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{Inscricao.objects.get().pk}/")
        if opcoes.get("java_script_enabled", True):
            with pagina.expect_navigation():
                pagina.locator("#modalidade").select_option(label="Ampla concorrência")
        return pagina

    return nova


def foto(pagina, texto="PAPEL FICTÍCIO", largura=1200, altura=1600):
    corpo = base64.b64decode(pagina.evaluate(DESENHAR, [largura, altura, texto]))
    return {"name": "IMG_4032.jpg", "mimeType": "image/jpeg", "buffer": corpo}


def deitada(pagina):
    """Como a câmera grava a foto em pé: os pontos deitados e o aviso de girar."""
    arquivo = foto(pagina, largura=1600, altura=1200)
    corpo = arquivo["buffer"]
    return arquivo | {"buffer": corpo[:2] + EXIF + corpo[2:]}


def fotografar(pagina, arquivo, n=0):
    with pagina.expect_file_chooser() as janela:
        pagina.locator(PENDENTES).nth(n).get_by_role("button", name="Tirar foto").click()
    janela.value.set_files(arquivo)


def tocar(pagina, nome, arquivo):
    with pagina.expect_file_chooser() as janela:
        pagina.get_by_role("dialog").get_by_role("button", name=nome).click()
    janela.value.set_files(arquivo)


def paginas(pagina):
    return pagina.locator(".paginas-da-foto li")


def guardado(nome=None):
    documento = DocumentoSubmetido.objects.get(**({"nome_original": nome} if nome else {}))
    with documento.arquivo.open() as arquivo:
        return documento, arquivo.read()


def folhas(corpo):
    """(largura, altura, giro) de cada página do PDF montado no aparelho."""
    achadas = re.findall(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\] /Rotate (\d+)", corpo)
    assert int(re.search(rb"/Count (\d+)", corpo)[1]) == len(achadas)
    assert corpo.startswith(b"%PDF-") and corpo.rstrip().endswith(b"%%EOF")
    return [(float(larg), float(alt), int(giro)) for larg, alt, giro in achadas]


def anexados(pagina, n):
    expect(pagina.get_by_text(f"{n} de 2 documentos obrigatórios anexados.")).to_be_visible(
        timeout=10_000
    )


@pytest.fixture
def devagar(monkeypatch):
    """O servidor demora a receber: é quando a lista se redesenha com a conferência aberta."""
    verdadeiro = views.anexar_documento

    def lento(*args, **kwargs):
        time.sleep(1.2)
        return verdadeiro(*args, **kwargs)

    monkeypatch.setattr(views, "anexar_documento", lento)


def subir_outro(pagina):
    pagina.locator(PENDENTES).nth(1).locator("[data-arquivo]").set_input_files(
        {"name": "b.pdf", "mimeType": "application/pdf", "buffer": pdf().read()}
    )


def test_fotografar_conferir_e_anexar(tela, abrir):
    pagina = abrir()
    enviados = []
    pagina.on("request", lambda p: enviados.append(p.url) if p.method == "POST" else None)
    campo = pagina.locator(PENDENTES).first
    expect(campo.get_by_text("ou foto.")).to_be_visible()
    tela.capturar(pagina, "pendentes")
    nome = campo.locator("[data-arquivo]").get_attribute("data-documento")

    fotografar(pagina, deitada(pagina))

    expect(pagina.get_by_text(PERGUNTA)).to_be_visible()
    expect(paginas(pagina)).to_have_count(1)
    tela.capturar(pagina, "conferir")
    assert enviados == [], "a foto não sai do aparelho antes de a pessoa confirmar"
    assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth")
    pagina.get_by_role("button", name="Sim, anexar").click()

    anexados(pagina, 1)
    expect(pagina.get_by_role("dialog")).to_have_count(0)
    tela.capturar(pagina, "anexado")
    documento, corpo = guardado()
    assert documento.nome_original == f"{nome}.pdf"
    [(largura, altura, giro)] = folhas(corpo)
    assert altura > largura and not giro, "a foto que a câmera gravou deitada sai em pé"
    assert b"Exif" not in corpo and b"CreationDate" not in corpo


def test_frente_e_verso_num_arquivo_so(tela, abrir):
    pagina = abrir()
    fotografar(pagina, foto(pagina, "FRENTE"))
    tocar(pagina, "Acrescentar o verso", foto(pagina, "VERSO"))
    expect(paginas(pagina)).to_have_count(2)
    tocar(pagina, "Acrescentar o verso", foto(pagina, "SOBRANDO", 1600, 1200))
    expect(paginas(pagina)).to_have_count(3)
    tela.capturar(pagina, "tres-paginas")
    pagina.get_by_role("button", name="Subir, página 3").click()
    pagina.get_by_role("button", name="Excluir, página 3").click()
    expect(paginas(pagina)).to_have_count(2)
    pagina.get_by_role("button", name="Girar, página 2").click()
    tocar(pagina, "Tirar outra, página 1", foto(pagina, "FRENTE DE NOVO", 1600, 1300))
    expect(paginas(pagina)).to_have_count(2)
    expect(paginas(pagina).first.locator("canvas")).to_have_attribute("width", "1100")
    pagina.get_by_role("button", name="Sim, anexar").click()

    anexados(pagina, 1)
    frente, verso = folhas(guardado()[1])
    assert frente[0] > frente[1] and not frente[2], "a foto trocada é a deitada"
    assert verso[0] > verso[1] and verso[2] == 90, "a terceira subiu, e ficou em segundo"


def test_a_foto_escolhida_no_campo_tambem_vira_pdf_e_no_computador(tela, abrir):
    pagina = abrir(DESKTOP, has_touch=False)
    expect(pagina.get_by_role("button", name="Tirar foto")).to_have_count(0)
    pagina.locator(PENDENTES).first.locator("[data-arquivo]").set_input_files(foto(pagina))
    expect(pagina.get_by_text(PERGUNTA)).to_be_visible()
    tela.capturar(pagina, "conferir-no-computador")
    pagina.get_by_role("button", name="Sim, anexar").click()
    anexados(pagina, 1)
    assert guardado()[1].startswith(b"%PDF-")


def test_o_pdf_escolhido_segue_sem_um_byte_de_diferenca(abrir):
    pagina = abrir()
    corpo = pdf(corpo=b"assinado digitalmente").read()
    pagina.locator(PENDENTES).first.locator("[data-arquivo]").set_input_files(
        {"name": "assinado.pdf", "mimeType": "application/pdf", "buffer": corpo}
    )
    anexados(pagina, 1)
    documento, recebido = guardado()
    assert recebido == corpo and documento.nome_original == "assinado.pdf"
    assert documento.content_hash == hashlib.sha256(corpo).hexdigest()


def test_cancelar_pergunta_e_nao_anexa_nada(abrir):
    pagina = abrir()
    perguntas = []
    respostas = iter([False, True])

    def responder(dialogo):
        perguntas.append(dialogo.message)
        dialogo.accept() if next(respostas) else dialogo.dismiss()

    pagina.on("dialog", responder)
    fotografar(pagina, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    pagina.keyboard.press("Escape")
    expect(paginas(pagina)).to_have_count(1)
    pagina.get_by_role("button", name="Cancelar").click()
    expect(pagina.get_by_role("dialog")).to_have_count(0)
    assert perguntas == ["Descartar a foto?"] * 2
    assert not DocumentoSubmetido.objects.exists()
    expect(pagina.get_by_role("button", name="Tirar foto").first).to_be_focused()
    fotografar(pagina, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)


def test_a_foto_que_o_aparelho_nao_abre_diz_e_oferece_outra(tela, abrir):
    pagina = abrir()
    fotografar(pagina, foto(pagina) | {"buffer": b"\xff\xd8\xff\xe0" + b"0" * 500})
    expect(pagina.get_by_text("não conseguiu abrir a foto")).to_be_visible()
    expect(pagina.get_by_role("button", name="Sim, anexar")).to_have_count(0)
    tela.capturar(pagina, "nao-abriu")
    tocar(pagina, "Tentar com outra foto", foto(pagina))
    pagina.get_by_role("button", name="Sim, anexar").click()
    anexados(pagina, 1)


def test_cancelar_enquanto_prepara_nao_traz_a_foto_de_volta(abrir):
    pagina = abrir()
    pagina.evaluate(
        """() => {
          const abrir = createImageBitmap;
          window.createImageBitmap = async (...a) => {
            await new Promise((r) => setTimeout(r, 800));
            return abrir(...a);
          };
        }"""
    )
    fotografar(pagina, foto(pagina))
    expect(pagina.get_by_text("Preparando a foto")).to_be_visible()
    pagina.get_by_role("button", name="Cancelar").click()
    pagina.wait_for_timeout(1500)
    expect(pagina.get_by_role("dialog")).to_have_count(0)
    expect(pagina.get_by_role("button", name="Tirar foto").first).to_be_visible()


def test_conferir_enquanto_outro_documento_sobe(abrir, devagar):
    """A resposta do outro troca a lista inteira, e a conferência aberta não se perde."""
    pagina = abrir()
    subir_outro(pagina)
    fotografar(pagina, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    expect(pagina.get_by_role("link", name="b.pdf", include_hidden=True)).to_have_count(
        1, timeout=10_000
    )
    pagina.get_by_role("button", name="Sim, anexar").click()
    anexados(pagina, 2)


def test_o_que_passa_do_limite_nao_se_anexa(abrir, settings):
    settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES = 150_000
    pagina = abrir()
    fotografar(pagina, foto(pagina))
    expect(pagina.get_by_role("button", name="Sim, anexar")).to_be_enabled()
    while paginas(pagina).count() < 4:
        quantas = paginas(pagina).count()
        tocar(pagina, "Acrescentar o verso", foto(pagina))
        expect(paginas(pagina)).to_have_count(quantas + 1)
    expect(pagina.get_by_text("passou do limite de tamanho")).to_be_visible()
    expect(pagina.get_by_role("button", name="Sim, anexar")).to_be_disabled()
    pagina.get_by_role("button", name="Excluir, página 4").click()
    pagina.get_by_role("button", name="Excluir, página 3").click()
    pagina.get_by_role("button", name="Excluir, página 2").click()
    expect(pagina.get_by_role("button", name="Sim, anexar")).to_be_enabled()
    expect(pagina.get_by_text("passou do limite de tamanho")).to_have_count(0)


def test_sem_script_continua_so_pdf(abrir):
    pagina = abrir(java_script_enabled=False)
    expect(pagina.get_by_text("Somente PDF").first).to_be_visible()
    expect(pagina.get_by_role("button", name="Tirar foto")).to_have_count(0)
    assert pagina.locator("[data-arquivo]").first.get_attribute("accept") == "application/pdf"


def test_ampliar_mostra_a_letra_pequena(abrir):
    pagina = abrir()
    fotografar(pagina, foto(pagina))
    folha = pagina.get_by_role("button", name="Ampliar a página 1")
    antes = folha.locator("canvas").bounding_box()["width"]
    folha.click()
    expect(folha).to_have_attribute("aria-pressed", "true")
    assert folha.locator("canvas").bounding_box()["width"] > 2 * antes
    assert folha.evaluate("f => f.scrollWidth > f.clientWidth"), "ampliada, a página se arrasta"


def test_sem_internet_o_pdf_da_foto_fica_para_tentar_de_novo(abrir):
    pagina = abrir()
    pagina.route(re.compile(r"/documentos/[0-9a-f-]+$"), lambda rota: rota.abort())
    fotografar(pagina, foto(pagina))
    pagina.get_by_role("button", name="Sim, anexar").click()
    de_novo = pagina.get_by_role("button", name="Tentar de novo")
    expect(de_novo).to_be_visible()
    pagina.unroute_all()
    de_novo.click()
    anexados(pagina, 1)
    assert guardado()[1].startswith(b"%PDF-")


def test_a_pagina_que_ia_seguir_sozinha_espera_a_foto(abrir, devagar):
    """ "Revisar" esperava o outro arquivo, e levava a conferência embora."""
    pagina = abrir()
    pagina.locator("#telefone").fill("(27) 99999-0000")
    subir_outro(pagina)
    pagina.get_by_role("button", name="Revisar inscrição").click()
    expect(pagina.get_by_text("A página segue sozinha")).to_be_visible()
    fotografar(pagina, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    pagina.wait_for_timeout(2000)
    expect(paginas(pagina)).to_have_count(1)
    pagina.get_by_role("button", name="Sim, anexar").click()
    anexados(pagina, 2)
    pagina.get_by_role("button", name="Revisar inscrição").click()
    expect(pagina.get_by_role("heading", name="Revisar e enviar")).to_be_visible(timeout=10_000)


def test_a_troca_de_modalidade_que_esperava_fica_para_depois_da_foto(abrir, devagar):
    pagina = abrir()
    antes = pagina.locator("#modalidade").input_value()
    subir_outro(pagina)
    pagina.locator("#modalidade").select_option(label="Pessoas pretas, pardas e indígenas")
    fotografar(pagina, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    expect(pagina.locator("#modalidade")).to_have_value(antes)
    expect(pagina.locator("#espera-do-anexo")).to_contain_text("A modalidade não mudou")
    pagina.get_by_role("button", name="Sim, anexar").click()
    anexados(pagina, 2)
    assert pagina.locator("input[name=acao]").count() == 0


def test_esc_repetido_nao_leva_as_paginas(abrir):
    pagina = abrir()
    pagina.on("dialog", lambda dialogo: dialogo.dismiss())
    fotografar(pagina, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    for _ in range(5):
        pagina.keyboard.press("Escape")
        pagina.wait_for_timeout(100)
    expect(paginas(pagina)).to_have_count(1)
    pagina.get_by_role("button", name="Sim, anexar").click()
    anexados(pagina, 1)


def test_sair_com_foto_por_anexar_pergunta(abrir):
    pagina = abrir()
    perguntas = []

    def ficar(dialogo):
        perguntas.append(dialogo.type)
        dialogo.dismiss()

    pagina.on("dialog", ficar)
    fotografar(pagina, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    pagina.evaluate("setTimeout(() => location.reload(), 0)")
    pagina.wait_for_timeout(800)
    assert perguntas == ["beforeunload"]
    # Falhou ao subir: o PDF da foto só existe na página.
    pagina.route(re.compile(r"/documentos/[0-9a-f-]+$"), lambda rota: rota.abort())
    pagina.get_by_role("button", name="Sim, anexar").click()
    expect(pagina.get_by_role("button", name="Tentar de novo")).to_be_visible()
    pagina.evaluate("setTimeout(() => location.reload(), 0)")
    pagina.wait_for_timeout(800)
    assert perguntas == ["beforeunload"] * 2
    expect(pagina.get_by_role("button", name="Tentar de novo")).to_be_visible()


def test_o_foco_volta_ao_documento_mesmo_com_a_lista_trocada(abrir, devagar):
    pagina = abrir()
    pagina.on("dialog", lambda dialogo: dialogo.accept())
    subir_outro(pagina)
    fotografar(pagina, foto(pagina))
    expect(pagina.get_by_role("link", name="b.pdf", include_hidden=True)).to_have_count(
        1, timeout=10_000
    )
    pagina.wait_for_timeout(300)
    pagina.get_by_role("button", name="Cancelar").click()
    expect(pagina.locator("li.requisito").first).to_be_focused()
    fotografar(pagina, foto(pagina))
    pagina.get_by_role("button", name="Sim, anexar").click()
    anexados(pagina, 2)
    expect(pagina.locator("li.requisito").first).to_be_focused()


def test_cancelada_a_foto_do_campo_nada_parece_escolhido(abrir):
    pagina = abrir()
    pagina.on("dialog", lambda dialogo: dialogo.accept())
    subir_outro(pagina)
    anexados(pagina, 1)
    pagina.locator(PENDENTES).first.locator("[data-arquivo]").set_input_files(foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    pagina.get_by_role("button", name="Cancelar").click()
    expect(pagina.locator(PENDENTES).locator("[data-nome-do-arquivo]")).to_have_text(
        "Nenhum arquivo escolhido"
    )


def test_duas_fotos_escolhidas_antes_de_o_script_chegar_se_conferem_uma_a_uma(abrir):
    pagina = abrir()
    pagina.evaluate(
        """async ([a, b]) => {
          const campos = document.querySelectorAll('#documentos [data-arquivo]');
          [a, b].forEach((corpo, i) => {
            const bytes = Uint8Array.from(atob(corpo), (c) => c.charCodeAt(0));
            const levar = new DataTransfer();
            levar.items.add(new File([bytes], `foto-${i}.jpg`, {type: 'image/jpeg'}));
            campos[i].files = levar.files;
            campos[i].dispatchEvent(new Event('change', {bubbles: true}));
          });
        }""",
        [base64.b64encode(foto(pagina, t)["buffer"]).decode() for t in ("UM", "DOIS")],
    )
    for n in (1, 2):
        expect(paginas(pagina)).to_have_count(1)
        pagina.get_by_role("button", name="Sim, anexar").click()
        anexados(pagina, n)
    expect(pagina.get_by_role("dialog")).to_have_count(0)


def test_o_documento_que_deixou_de_ser_pedido_nao_recebe_a_foto(abrir):
    pagina = abrir()
    fotografar(pagina, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    pagina.evaluate("document.querySelector('#documentos li.requisito').remove()")
    pagina.get_by_role("button", name="Sim, anexar").click()
    expect(pagina.get_by_text("deixou de ser pedido")).to_be_visible()
    assert not DocumentoSubmetido.objects.exists()


def test_navegador_sem_os_recursos_continua_so_pdf(tela, abrir):
    pagina = abrir()
    pagina.context.add_init_script("delete window.createImageBitmap")
    pagina.reload()
    expect(pagina.get_by_text("Somente PDF").first).to_be_visible()
    expect(pagina.get_by_role("button", name="Tirar foto")).to_have_count(0)


def test_o_teclado_ve_onde_esta_no_campo_de_arquivo(abrir):
    """O botão novo ficou entre o campo e o rótulo, e o anel de foco ia para ele."""
    pagina = abrir(DESKTOP, has_touch=False)
    pagina.get_by_role("button", name="Sair").focus()
    for _ in range(40):
        pagina.keyboard.press("Tab")
        if pagina.evaluate("document.activeElement.matches('[data-arquivo]')"):
            break
    rotulo = pagina.locator(PENDENTES).first.locator("label.botao-arquivo")
    assert rotulo.evaluate("r => getComputedStyle(r).outlineStyle") == "solid"
