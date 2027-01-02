"""As telas enxutas da inscrição, no tamanho do celular (288)."""

import re

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from tests.fixtures.candidato import pdf  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR  # noqa: E402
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


def test_o_documento_anexado_encolhe(abrir):  # noqa: F811
    pagina = abrir(CELULAR)
    lista = pagina.locator("#documentos .requisitos-lista")
    antes = lista.bounding_box()["height"]
    anexar_todos(pagina, "identidade.pdf")
    assert lista.bounding_box()["height"] < antes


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
