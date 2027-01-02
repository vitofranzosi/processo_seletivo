"""As telas enxutas da inscrição, no tamanho do celular (288)."""

import re

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.core import mail  # noqa: E402

from tests.fixtures.candidato import PERFIL_DOCENTE, pdf  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, Tela  # noqa: E402
from tests.navegador.test_jornada_no_iphone import MAIS_ESTREITA, abrir  # noqa: E402,F401

pytestmark = pytest.mark.django_db(transaction=True)
SOBRA = "document.documentElement.scrollWidth - document.documentElement.clientWidth"
COMPRIDO = "comprovante_de_residencia_do_estado_do_espirito_santo_digitalizado.pdf"


def anexar_todos(pagina, nome=COMPRIDO):
    pendentes = pagina.locator("#documentos form[data-envio]:not(details form)")
    while faltam := pendentes.count():
        pendentes.first.locator("[data-arquivo]").set_input_files(
            {"name": nome, "mimeType": "application/pdf", "buffer": pdf().read()}
        )
        expect(pendentes).to_have_count(faltam - 1)


def test_anexado_o_documento_recolhe_o_que_servia_para_anexar(abrir):  # noqa: F811
    """Fica o nome, o arquivo e as gavetas. A altura não se mede: com instrução de uma linha só e
    letra larga, o que entra ocupa mais do que o que sai."""
    pagina = abrir(CELULAR)
    primeiro = pagina.locator("#documentos .requisito").first
    escolher = primeiro.locator("label.botao-arquivo")
    expect(escolher).to_be_visible()
    anexar_todos(pagina, "identidade.pdf")
    expect(primeiro.get_by_role("link", name="identidade.pdf")).to_be_visible()
    expect(escolher).to_be_hidden()
    expect(primeiro.get_by_text("Frente e verso em arquivo único.")).to_be_hidden()


@pytest.mark.parametrize("tamanho", [CELULAR, MAIS_ESTREITA], ids=["375", "176"])
def test_com_nome_comprido_as_gavetas_abrem_e_nada_rola_para_o_lado(abrir, tamanho):  # noqa: F811
    """FR-19403 e SC-12401."""
    pagina = abrir(tamanho)
    primeiro = pagina.locator("#documentos .requisito").first
    expect(primeiro.get_by_text("Frente e verso em arquivo único.")).to_be_visible()

    anexar_todos(pagina)

    assert pagina.evaluate(SOBRA) <= 0
    expect(primeiro.get_by_text("Frente e verso em arquivo único.")).to_be_hidden()
    primeiro.get_by_text("O que o Edital pede").click()
    expect(primeiro.get_by_text("Frente e verso em arquivo único.")).to_be_visible()
    primeiro.get_by_text("Trocar ou remover").click()
    expect(primeiro.get_by_role("button", name="Remover")).to_be_visible()
    assert pagina.evaluate(SOBRA) <= 0


def test_a_caixa_da_situacao_conserva_o_prazo_depois_de_anexar(abrir):  # noqa: F811
    """FR-19401: o bloco volta do servidor, e a caixa com ele."""
    pagina = abrir(CELULAR)
    caixa = pagina.locator("#resumo-documentos")
    prazo = re.compile(r"Envie até \d\d/\d\d/\d{4} às \d\dh\d\d")
    expect(caixa).to_contain_text(prazo)
    expect(caixa).to_contain_text("documentos")
    with pagina.expect_navigation():
        pagina.locator("#modalidade input[type=radio]").first.check()
    anexar_todos(pagina)
    expect(caixa).to_contain_text(prazo)
    expect(caixa).to_contain_text("Falta revisar e enviar.")
    expect(pagina.get_by_text("O envio é na próxima tela.")).to_be_visible()


def test_cada_gaveta_e_cada_botao_dizem_de_que_documento_sao(abrir):  # noqa: F811
    """UX-7802, para quem ouve a tela."""
    pagina = abrir(CELULAR)
    campo = pagina.locator("#documentos [data-arquivo]").first
    expect(campo).to_have_accessible_description(re.compile("10 MB"))
    anexar_todos(pagina)
    primeiro = pagina.locator("#documentos .requisito").first
    nome = primeiro.locator(".nome").inner_text().replace("✓", "").strip()
    for gaveta in ("O que o Edital pede em", "Trocar ou remover"):
        assert f"{gaveta} {nome}" in " ".join(
            primeiro.locator("summary", has_text=gaveta.split(" em")[0]).text_content().split()
        )


@pytest.fixture
def ate_os_dados(navegador, live_server, settings, request, selecao):
    """Da vaga a "Seus dados", com um e-mail novo."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    tela = Tela(navegador, live_server, request.node.name)

    def ir(tamanho):
        pagina = tela._nova(tamanho)
        pagina.goto(f"{live_server.url}/selecoes/{selecao.id}/")
        pagina.locator(f'form[action$="/vagas/{PERFIL_DOCENTE}/inscrever"] button').click()
        mail.outbox.clear()
        pagina.get_by_label("Seu e-mail").fill("nova@exemplo.test")
        pagina.get_by_role("button", name="Receber código de acesso").click()
        pagina.wait_for_url("**/acesso/codigo")
        assert pagina.evaluate(SOBRA) <= 0
        codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
        pagina.get_by_label("Código de seis dígitos").fill(codigo)
        pagina.get_by_role("button", name="Continuar a inscrição").click()
        pagina.wait_for_url("**/meus-dados")
        return pagina

    yield ir
    tela.fechar()
    assert tela.violacoes == [], "violação da política de conteúdo no console"


def test_trocar_de_vaga_pergunta_so_a_quem_digitou(ate_os_dados):
    """Decisão do usuário: o aviso saiu da tela, e a pergunta vem na hora de perder."""
    pagina = ate_os_dados(CELULAR)
    perguntas = []

    def nao(dialogo):
        perguntas.append(dialogo.message)
        dialogo.dismiss()

    pagina.on("dialog", nao)
    troca = pagina.get_by_role("link", name="Trocar vaga")
    pagina.get_by_label("Nome civil completo").fill("Pessoa de Teste")
    troca.click()
    assert perguntas == ["O que você digitou não será salvo. Trocar de vaga?"]
    expect(pagina.get_by_label("Nome civil completo")).to_have_value("Pessoa de Teste")

    # Recusada pelo servidor, a página volta com o que ela digitou, ainda por salvar.
    pagina.get_by_role("button", name="Salvar e continuar").click()
    expect(pagina.locator("#erro-cpf")).to_be_visible()
    troca.click()
    assert len(perguntas) == 2

    pagina.remove_listener("dialog", nao)
    pagina.goto(pagina.url)
    troca.click()
    pagina.wait_for_url("**/selecoes/*/")


def test_com_a_letra_larga_os_dados_cabem_na_primeira_tela(ate_os_dados):
    """UX-7801, com a letra que só a CI tinha."""
    pagina = ate_os_dados(CELULAR)
    pagina.evaluate(LETRA_LARGA)
    for parte in (
        pagina.locator(".vaga-do-destino"),
        pagina.get_by_role("button", name="Salvar e continuar"),
    ):
        expect(parte).to_be_in_viewport(ratio=1)


def test_ampliados_o_codigo_e_os_dados_nao_rolam_para_o_lado(ate_os_dados):
    assert ate_os_dados(MAIS_ESTREITA).evaluate(SOBRA) <= 0


# A letra do Linux é mais larga que a do macOS, e foi ela que mostrou o que a suíte
# local não via (#885).
LETRA_LARGA = """async () => {
  const folha = new CSSStyleSheet();
  folha.replaceSync("*{font-family:Verdana,'DejaVu Sans',sans-serif !important}");
  document.adoptedStyleSheets = [folha];
  await new Promise(pronto => requestAnimationFrame(() => requestAnimationFrame(pronto)));
}"""


def test_a_troca_que_desce_de_linha_fica_sob_o_nome_do_arquivo(abrir):  # noqa: F811
    pagina = abrir({"width": 320, "height": 640})
    anexar_todos(pagina, "identidade.pdf")
    pagina.evaluate(LETRA_LARGA)
    documento = pagina.locator("#documentos .requisito").first
    arquivo = documento.get_by_role("link", name="identidade.pdf").bounding_box()
    for gaveta in (".envio-de-novo", "details:not(.envio-de-novo)"):
        caixa = documento.locator(gaveta).bounding_box()
        assert caixa["y"] > arquivo["y"] and abs(caixa["x"] - arquivo["x"]) < 1, gaveta


def test_com_a_letra_larga_e_a_pagina_ampliada_nada_rola_para_o_lado(abrir):  # noqa: F811
    """SC-12401, do rascunho à conclusão, com as gavetas abertas."""
    pagina = abrir(MAIS_ESTREITA)
    for radio in ("modalidade", "grupo"):
        campo = pagina.locator(f"input[name={radio}]").first
        if radio == "modalidade":
            with pagina.expect_navigation():
                campo.check()
        else:
            campo.check()
    pagina.locator("#telefone").fill("(27) 99999-0000")
    anexar_todos(pagina)
    # Fechada, a gaveta também mede o que guarda: foi assim que a CI rolou, e a aberta não.
    pagina.evaluate(LETRA_LARGA)
    assert pagina.evaluate(SOBRA) <= 0, "gavetas fechadas"
    for gaveta in pagina.locator("#documentos summary").all():
        gaveta.click()
    pagina.evaluate(LETRA_LARGA)
    assert pagina.evaluate(SOBRA) <= 0, "sua inscrição"

    pagina.get_by_role("button", name="Revisar inscrição").click()
    pagina.wait_for_url("**/revisao")
    pagina.evaluate(LETRA_LARGA)
    assert pagina.evaluate(SOBRA) <= 0, "revisão"

    pagina.locator("#veracidade").check()
    pagina.locator("#ciencia").check()
    pagina.get_by_role("button", name="Enviar inscrição").click()
    expect(pagina.get_by_role("heading", name="Sua inscrição foi enviada")).to_be_visible()
    pagina.evaluate(LETRA_LARGA)
    assert pagina.evaluate(SOBRA) <= 0, "conclusão"
