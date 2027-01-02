"""A foto que vira PDF onde escolher não é enviar: a convocação e a identificação (287).

As fotos são desenhadas pelo próprio navegador, como em `test_jornada_da_foto.py`.
`NAVEGADOR_CAPTURAS=<pasta>` grava as telas.
"""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.coincidencias.models import EvidenciaDeIdentificacao  # noqa: E402
from processo_seletivo.convocacao.models import ApresentacaoDeDocumento  # noqa: E402
from tests.fixtures import documentos_da_convocacao as d  # noqa: E402
from tests.fixtures import responsavel as r  # noqa: E402
from tests.fixtures.arquivo_pdf import pdf_de  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP  # noqa: E402
from tests.navegador.test_jornada_da_foto import (  # noqa: E402
    PERGUNTA,
    TOQUE,
    folhas,
    foto,
    paginas,
    tocar,
)
from tests.navegador.test_jornada_do_atendimento import fx, tela  # noqa: E402, F401
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)
USAR = "Sim, usar este documento"
CERTIDAO = "Certidão de nascimento ou casamento"
RESIDENCIA = "Comprovante de residência"
AINDA_NAO = "Selecionado — ainda não enviado."


@pytest.fixture
def abrir(tela, gestor, api_client, manager_headers, process_payload):  # noqa: F811
    """A convocação de uma pessoa, com quatro documentos a enviar."""
    cenario = d.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=d.documentos_do_aluno(),
        prefixo="nav-foto-287",
    )
    pessoa, convocacao = d.convocar_primeira(
        cenario, gestor, vencimento=timezone.now() + timedelta(days=5)
    )
    d.comunicar(cenario[0], gestor, convocacao)

    def nova(viewport=CELULAR, **opcoes):
        pagina = tela.candidato(pessoa, viewport=viewport, **(opcoes or TOQUE))
        pagina.goto(tela.servidor.url + reverse("portal:convocacao", args=[pessoa.id]))
        return pagina

    return nova


@pytest.fixture
def identificacao(tela, caso_de_cpf_da_maria):  # noqa: F811
    inscricao = caso_de_cpf_da_maria.inscricao

    def nova(viewport=CELULAR, **opcoes):
        pagina = tela.candidato(inscricao, viewport=viewport, **(opcoes or TOQUE))
        pagina.goto(tela.servidor.url + reverse("portal:identificacao", args=[inscricao.id]))
        return pagina

    return nova


def cartao(pagina, nome):
    return pagina.locator(f'.cartao-do-documento[data-documento="{nome}"]')


def fotografar(pagina, onde, arquivo):
    with pagina.expect_file_chooser() as janela:
        onde.get_by_role("button", name="Tirar foto").click()
    janela.value.set_files(arquivo)


def usar(pagina):
    expect(pagina.get_by_text(PERGUNTA)).to_be_visible()
    pagina.get_by_role("button", name=USAR).click()
    expect(pagina.get_by_role("dialog")).to_have_count(0)


def enviar(pagina):
    with pagina.expect_navigation():
        pagina.locator("[data-enviar-os-escolhidos]").click()
    pagina.wait_for_load_state()


def escolher_pelo_seletor(pagina, onde, arquivo):
    """Pelo botão, como a pessoa: é no toque que o navegador mostra o que já estava escolhido."""
    with pagina.expect_file_chooser() as janela:
        onde.locator("label.botao-arquivo").click()
    janela.value.set_files(arquivo)


def pdf(nome, corpo=b"documento ficticio"):
    return {"name": nome, "mimeType": "application/pdf", "buffer": pdf_de(corpo)}


def bytes_de(registro):
    with registro.arquivo.open() as arquivo:
        return arquivo.read()


def perguntas_ao_sair(pagina):
    vistas = []

    def ficar(dialogo):
        vistas.append(dialogo.type)
        dialogo.dismiss()

    pagina.on("dialog", ficar)
    return vistas


def tentar_sair(pagina):
    pagina.evaluate("setTimeout(() => location.reload(), 0)")
    pagina.wait_for_timeout(800)


# --- A convocação -------------------------------------------------------------------------------


def test_fotografar_conferir_e_enviar_na_convocacao(tela, abrir):  # noqa: F811
    pagina = abrir()
    enviados = []
    pagina.on("request", lambda p: enviados.append(p.url) if p.method == "POST" else None)
    perguntas = perguntas_ao_sair(pagina)
    certidao, residencia = cartao(pagina, CERTIDAO), cartao(pagina, RESIDENCIA)
    expect(pagina.get_by_text("ou uma foto. Depois, envie todos")).to_be_visible()
    expect(pagina.get_by_text("Escolha o arquivo de cada documento acima.")).to_be_visible()
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "convocacao")

    fotografar(pagina, certidao, foto(pagina, "FRENTE"))
    expect(paginas(pagina)).to_have_count(1)
    tocar(pagina, "Acrescentar o verso", foto(pagina, "VERSO", 1600, 1200))
    expect(paginas(pagina)).to_have_count(2)
    expect(pagina.get_by_role("button", name="Sim, anexar")).to_have_count(0)
    tela.capturar(pagina, "conferir")
    usar(pagina)

    expect(certidao.get_by_text(f"{CERTIDAO}.pdf")).to_be_visible()
    expect(certidao.get_by_text(AINDA_NAO)).to_be_visible()
    expect(pagina.get_by_text("1 de 4 arquivos selecionados")).to_be_visible()
    assert enviados == [], "confirmar a foto não envia nada"
    escolher_pelo_seletor(pagina, residencia, pdf("conta.pdf"))
    expect(pagina.get_by_text("2 de 4 arquivos selecionados")).to_be_visible()
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "escolhidos")
    enviar(pagina)

    expect(pagina.locator("#confirmacao")).to_contain_text("2")
    assert perguntas == [], "depois de enviar, não há o que perder"
    recebidos = {a.nome_original: bytes_de(a) for a in ApresentacaoDeDocumento.objects.all()}
    assert set(recebidos) == {f"{CERTIDAO}.pdf", "conta.pdf"}
    frente, verso = folhas(recebidos[f"{CERTIDAO}.pdf"])
    assert frente[1] > frente[0] and verso[0] > verso[1]
    assert recebidos["conta.pdf"] == pdf_de(b"documento ficticio"), "o PDF segue sem mudar"


def test_cancelar_a_foto_devolve_o_arquivo_que_estava_escolhido(abrir):
    pagina = abrir()
    pagina.on("dialog", lambda dialogo: dialogo.accept())
    certidao = cartao(pagina, CERTIDAO)
    # Sem nada escolhido, cancelar deixa como estava.
    escolher_pelo_seletor(pagina, certidao, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    pagina.get_by_role("button", name="Cancelar").click()
    expect(certidao.get_by_text("Nenhum arquivo escolhido")).to_be_visible()
    expect(certidao.get_by_text(AINDA_NAO)).to_be_hidden()

    escolher_pelo_seletor(pagina, certidao, pdf("certidao-certa.pdf"))
    escolher_pelo_seletor(pagina, certidao, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    pagina.get_by_role("button", name="Cancelar").click()
    expect(certidao.get_by_text("certidao-certa.pdf")).to_be_visible()
    enviar(pagina)
    assert ApresentacaoDeDocumento.objects.get().nome_original == "certidao-certa.pdf"


def test_o_removido_nao_volta_com_o_cancelamento(abrir):
    """O arquivo guardado é o da abertura do seletor, e não o último que passou por ali."""
    pagina = abrir()
    pagina.on("dialog", lambda dialogo: dialogo.accept())
    certidao = cartao(pagina, CERTIDAO)
    escolher_pelo_seletor(pagina, certidao, pdf("errado.pdf"))
    certidao.get_by_role("button", name="Remover a escolha").click()
    escolher_pelo_seletor(pagina, certidao, foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    pagina.get_by_role("button", name="Cancelar").click()
    expect(certidao.get_by_text("Nenhum arquivo escolhido")).to_be_visible()
    assert certidao.locator("[data-arquivo]").evaluate("c => c.files.length") == 0


def test_a_foto_escolhida_no_campo_tambem_no_computador(tela, abrir):  # noqa: F811
    pagina = abrir(DESKTOP, has_touch=False)
    expect(pagina.get_by_role("button", name="Tirar foto")).to_have_count(0)
    certidao = cartao(pagina, CERTIDAO)
    escolher_pelo_seletor(pagina, certidao, foto(pagina))
    usar(pagina)
    expect(certidao.get_by_text(AINDA_NAO)).to_be_visible()
    tela.capturar(pagina, "computador")
    enviar(pagina)
    assert ApresentacaoDeDocumento.objects.get().nome_original == f"{CERTIDAO}.pdf"


def test_sair_com_foto_escolhida_pergunta_e_a_removida_nao(abrir):
    pagina = abrir()
    perguntas = perguntas_ao_sair(pagina)
    certidao = cartao(pagina, CERTIDAO)
    fotografar(pagina, certidao, foto(pagina))
    usar(pagina)
    tentar_sair(pagina)
    assert perguntas == ["beforeunload"]
    expect(certidao.get_by_text(AINDA_NAO)).to_be_visible()
    certidao.get_by_role("button", name="Remover a escolha").click()
    tentar_sair(pagina)
    assert perguntas == ["beforeunload"]


def test_a_internet_que_cai_deixa_a_foto_escolhida(abrir):
    pagina = abrir()
    perguntas = perguntas_ao_sair(pagina)
    certidao = cartao(pagina, CERTIDAO)
    fotografar(pagina, certidao, foto(pagina))
    usar(pagina)
    envio = re.compile(r"/convocacao/documentos/")
    rotas = []

    def cair(rota):
        # Durante o envio, não se começa outra foto.
        rotas.append(pagina.evaluate("document.querySelector('[data-tirar-foto]').disabled"))
        rota.abort()

    pagina.route(lambda url: bool(envio.search(url)), cair)
    pagina.locator("[data-enviar-os-escolhidos]").click()
    expect(pagina.get_by_text("a conexão falhou")).to_be_visible()
    assert rotas == [True]
    expect(certidao.get_by_role("button", name="Tirar foto")).to_be_enabled()
    expect(certidao.get_by_text(AINDA_NAO)).to_be_visible()
    tentar_sair(pagina)
    assert perguntas == ["beforeunload"]
    pagina.unroute_all()
    enviar(pagina)
    assert bytes_de(ApresentacaoDeDocumento.objects.get()).startswith(b"%PDF-")


def test_substituir_o_enviado_por_uma_foto(tela, abrir):  # noqa: F811
    pagina = abrir()
    escolher_pelo_seletor(pagina, cartao(pagina, CERTIDAO), pdf("primeiro.pdf"))
    enviar(pagina)
    certidao = cartao(pagina, CERTIDAO)
    certidao.locator("summary", has_text="Substituir").click()
    expect(certidao.get_by_text("em PDF ou foto")).to_be_visible()
    fotografar(pagina, certidao, foto(pagina))
    usar(pagina)
    tela.capturar(pagina, "substituir")
    enviar(pagina)
    nomes = list(
        ApresentacaoDeDocumento.objects.order_by("numero").values_list("nome_original", flat=True)
    )
    assert nomes == ["primeiro.pdf", f"{CERTIDAO}.pdf"]


def test_a_mesma_foto_em_dois_documentos_avisa_e_o_lote_parcial_guarda_a_segunda(abrir):
    pagina = abrir()
    perguntas = perguntas_ao_sair(pagina)
    certidao, residencia = cartao(pagina, CERTIDAO), cartao(pagina, RESIDENCIA)
    arquivo = foto(pagina)
    for onde in (certidao, residencia):
        fotografar(pagina, onde, arquivo)
        usar(pagina)
    expect(certidao.get_by_text(f"o mesmo que você escolheu para {RESIDENCIA}")).to_be_visible()
    vezes = []

    def so_a_primeira(rota):
        vezes.append(rota.request.url)
        rota.continue_() if len(vezes) == 1 else rota.abort()

    pagina.route(re.compile(r"/convocacao/documentos/"), so_a_primeira)
    pagina.locator("[data-enviar-os-escolhidos]").click()
    expect(pagina.get_by_text("a conexão falhou")).to_be_visible()
    expect(residencia.get_by_text(AINDA_NAO)).to_be_visible()
    tentar_sair(pagina)
    assert perguntas == ["beforeunload"]
    residencia.get_by_role("button", name="Remover a escolha").click()
    tentar_sair(pagina)
    assert perguntas == ["beforeunload"], "a que chegou não conta mais"
    assert ApresentacaoDeDocumento.objects.count() == 1


@pytest.mark.parametrize("sem", ["script", "recursos"])
def test_a_convocacao_sem_os_recursos_fica_como_era(abrir, sem):
    if sem == "script":
        pagina = abrir(java_script_enabled=False)
        expect(cartao(pagina, CERTIDAO).get_by_role("button", name="Enviar")).to_be_visible()
    else:
        pagina = abrir()
        pagina.context.add_init_script("delete window.DataTransfer")
        pagina.reload()
        expect(pagina.get_by_text("Escolha um arquivo PDF, de até")).to_be_visible()
    expect(pagina.get_by_text("Escolher arquivo PDF").first).to_be_visible()
    expect(pagina.get_by_role("button", name="Tirar foto")).to_have_count(0)
    assert pagina.locator("[data-arquivo]").first.get_attribute("accept") == "application/pdf"


def test_o_requerimento_assinado_a_mao_vai_num_pdf_so(tela, fx):  # noqa: F811
    cenario = r.montar(fx, "nav-foto-assinado")
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    pagina = tela.candidato(cenario.pessoa, **TOQUE)
    pagina.goto(tela.servidor.url + reverse("portal:convocacao", args=[cenario.pessoa.id]))
    assinado = cartao(pagina, r.NOME)
    expect(
        assinado.get_by_text("Se a assinatura for digital, envie o PDF original")
    ).to_be_visible()
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "requerimento")
    # Com outra foto escolhida, baixar o Requerimento não é sair da página.
    perguntas = perguntas_ao_sair(pagina)
    fotografar(pagina, cartao(pagina, "Certidão de nascimento"), foto(pagina))
    usar(pagina)
    with pagina.expect_download() as baixado:
        assinado.get_by_role("link", name="Baixar o Requerimento para assinar").click()
    assert baixado.value.path().read_bytes().startswith(b"%PDF")
    pagina.locator("a[href^='mailto:']").first.click()
    pagina.wait_for_timeout(1200)
    assert perguntas == []
    tentar_sair(pagina)
    assert perguntas == ["beforeunload"], "a exceção é do toque, e não da página"
    fotografar(pagina, assinado, foto(pagina, "PÁGINA 1"))
    expect(paginas(pagina)).to_have_count(1)
    tocar(pagina, "Acrescentar o verso", foto(pagina, "PÁGINA 2"))
    expect(paginas(pagina)).to_have_count(2)
    usar(pagina)
    enviar(pagina)
    recebido = ApresentacaoDeDocumento.objects.get(nome_original__startswith="Requerimento")
    assert recebido.nome_original.startswith("Requerimento de Matrícula assinado")
    assert len(folhas(bytes_de(recebido))) == 2


def test_com_a_sessao_expirada_baixar_leva_a_tela_de_acesso(tela, fx):  # noqa: F811
    """O navegador não pode guardar a tela de acesso como se fosse o Requerimento."""
    cenario = r.montar(fx, "nav-foto-expirada")
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    pagina = tela.candidato(cenario.pessoa, **TOQUE)
    convocacao = tela.servidor.url + reverse("portal:convocacao", args=[cenario.pessoa.id])
    pagina.goto(convocacao)
    pagina.context.clear_cookies()
    with pagina.expect_navigation():
        pagina.get_by_role("link", name="Baixar o Requerimento para assinar").click()
    assert pagina.url != convocacao


# --- A identificação ----------------------------------------------------------------------------


def test_fotografar_conferir_e_enviar_na_identificacao(tela, identificacao):  # noqa: F811
    pagina = identificacao()
    perguntas = perguntas_ao_sair(pagina)
    falta = pagina.get_by_text("Falta enviar: toque em “Enviar documento”.")
    expect(pagina.get_by_text("ou foto.")).to_be_visible()
    expect(falta).to_have_count(0)
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "identificacao")
    fotografar(pagina, pagina.locator("main"), foto(pagina))
    usar(pagina)
    expect(falta).to_be_visible()
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "identificacao-escolhida")
    assert not EvidenciaDeIdentificacao.objects.exists(), "confirmar a foto não envia nada"
    tentar_sair(pagina)
    assert perguntas == ["beforeunload"]

    pagina.get_by_role("button", name="Enviar documento").click()
    expect(pagina.get_by_role("heading", name="Documento recebido")).to_be_visible()
    assert perguntas == ["beforeunload"], "enviar não pergunta"
    evidencia = EvidenciaDeIdentificacao.objects.get()
    assert evidencia.nome_original == "Documento de identificação.pdf"
    assert len(folhas(bytes_de(evidencia))) == 1


def test_na_identificacao_o_pdf_segue_sem_mudar_e_apaga_o_aviso(identificacao):
    pagina = identificacao()
    campo = pagina.locator("#id_arquivo")
    with pagina.expect_file_chooser() as janela:
        campo.click()
    janela.value.set_files(foto(pagina))
    usar(pagina)
    expect(pagina.get_by_text("Falta enviar")).to_be_visible()
    campo.set_input_files(pdf("identidade.pdf"))
    expect(pagina.get_by_text("Falta enviar")).to_have_count(0)
    pagina.get_by_role("button", name="Enviar documento").click()
    expect(pagina.get_by_role("heading", name="Documento recebido")).to_be_visible()
    evidencia = EvidenciaDeIdentificacao.objects.get()
    assert evidencia.nome_original == "identidade.pdf"
    assert bytes_de(evidencia) == pdf_de(b"documento ficticio")


ENVIAR_E_INTERROMPER = """async (corpo) => {
  const espera = (ms) => new Promise((f) => setTimeout(f, ms));
  const campo = document.getElementById('id_arquivo');
  const botao = document.querySelector('[data-tirar-foto]');
  const sair = () => !window.dispatchEvent(new Event('beforeunload', {cancelable: true}));
  campo.form.requestSubmit();
  await espera(300);
  const clique = new MouseEvent('click', {bubbles: true, cancelable: true});
  const visto = {travado: botao.disabled, campoAbre: campo.dispatchEvent(clique), pergunta: sair()};
  window.stop();
  return visto;
}"""


def test_na_identificacao_nao_se_comeca_foto_durante_o_envio(identificacao):
    """E o envio interrompido devolve a página: a foto continua ali, e sair volta a perguntar."""
    pagina = identificacao()
    # O envio fica preso no navegador. Demorado no servidor, ele seguia vivo depois de
    # interrompido, e terminava no banco já limpo, dentro do teste seguinte.
    presos = []
    pagina.route(
        "**/identificacao/",
        lambda rota: presos.append(rota) if rota.request.method == "POST" else rota.continue_(),
    )
    pagina.clock.install()
    perguntas = perguntas_ao_sair(pagina)
    fotografar(pagina, pagina.locator("main"), foto(pagina))
    usar(pagina)
    expect(pagina.get_by_text("Falta enviar")).to_be_visible()
    visto = pagina.evaluate(ENVIAR_E_INTERROMPER)
    assert visto == {"travado": True, "campoAbre": False, "pergunta": False}
    assert len(presos) == 1
    pagina.clock.run_for(61_000)
    expect(pagina.get_by_role("button", name="Tirar foto")).to_be_enabled()
    expect(pagina.get_by_text("Falta enviar")).to_be_visible()
    tentar_sair(pagina)
    assert perguntas == ["beforeunload"]


def test_a_foto_arrastada_e_cancelada_devolve_o_ultimo_arquivo(identificacao):
    pagina = identificacao(DESKTOP, has_touch=False)
    pagina.on("dialog", lambda dialogo: dialogo.accept())
    campo = pagina.locator("#id_arquivo")
    for nome in ("velho.pdf", "novo.pdf"):
        with pagina.expect_file_chooser() as janela:
            campo.click()
        janela.value.set_files(pdf(nome))
    # Soltar um arquivo no campo não clica nele: o navegador troca o arquivo e avisa.
    campo.evaluate("c => c.dispatchEvent(new DragEvent('drop', {bubbles: true}))")
    campo.set_input_files(foto(pagina))
    expect(paginas(pagina)).to_have_count(1)
    pagina.get_by_role("button", name="Cancelar").click()
    assert campo.evaluate("c => c.files[0].name") == "novo.pdf"


def test_a_identificacao_sem_script_fica_como_era(identificacao):
    pagina = identificacao(java_script_enabled=False)
    expect(pagina.get_by_text("Somente PDF")).to_be_visible()
    expect(pagina.get_by_role("button", name="Tirar foto")).to_have_count(0)
    assert pagina.locator("#id_arquivo").get_attribute("accept") == "application/pdf,.pdf"
