"""O que o Safari do iPhone mostrou e o Chromium não mostra (283).

A suíte não tem Safari. Os casos fixam o que o script e a folha fazem por ele, e o percurso no
simulador está em `specs/283-o-que-falta-aparece-no-iphone/`.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from tests.fixtures.grupos import publicar_selecao_com_grupos  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
# O que sobra de um celular comum com a página ampliada a 200%.
AMPLIADA = {"width": 190, "height": 430}
# A letra do Linux é mais larga que a do macOS: a 190 px, só a CI via a palavra comprida passar da
# borda. Um pouco mais estreita, a página acusa nos dois.
MAIS_ESTREITA = {"width": 176, "height": 430}


@pytest.fixture
def abrir(
    navegador,
    live_server,
    settings,
    request,
    raiz_de_arquivos,
    api_client,
    manager_headers,
    process_payload,
):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    edital = publicar_selecao_com_grupos(api_client, manager_headers, process_payload)
    pessoa = Pessoa(edital).ate_abrir()
    tela = Tela(navegador, live_server, request.node.name)

    def na_inscricao(viewport, caminho=""):
        pagina = tela._nova(viewport)
        cookie = pessoa.client.cookies["sessionid"].value
        pagina.context.add_cookies([{"name": "sessionid", "value": cookie, "url": live_server.url}])
        pagina.goto(
            f"{live_server.url}{caminho or f'/selecoes/inscricoes/{Inscricao.objects.get().pk}/'}"
        )
        return pagina

    na_inscricao.edital = edital
    yield na_inscricao
    tela.fechar()
    assert tela.violacoes == [], "violação da política de conteúdo no console"


def test_a_opcao_que_falta_vem_para_a_tela(abrir):
    """O navegador avisa que a escolha falta. O Safari para aí: quem rola até ela é o script."""
    pagina = abrir(CELULAR)
    pagina.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    grupo = pagina.locator("input[name=grupo]").first
    expect(grupo).not_to_be_in_viewport()

    grupo.evaluate("campo => campo.dispatchEvent(new Event('invalid'))")

    expect(grupo).to_be_in_viewport()


def test_faltando_mais_de_um_vale_o_primeiro(abrir):
    """O telefone vem antes na página, e é a ele que o navegador leva."""
    pagina = abrir(CELULAR)
    pagina.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    antes = pagina.evaluate("window.scrollY")

    pagina.evaluate(
        """() => {
          for (const nome of ["telefone", "grupo"]) {
            document.querySelector(`[name=${nome}]`).dispatchEvent(new Event("invalid"));
          }
        }"""
    )

    assert pagina.evaluate("window.scrollY") == antes


@pytest.mark.parametrize("tamanho", [AMPLIADA, MAIS_ESTREITA], ids=["190", "176"])
def test_ampliada_a_pagina_nao_rola_para_o_lado(abrir, tamanho):
    inscricao = Inscricao.objects.get().pk
    for caminho in (
        f"/selecoes/{abrir.edital.id}/",
        f"/selecoes/inscricoes/{inscricao}/",
        f"/selecoes/inscricoes/{inscricao}/revisao",
    ):
        pagina = abrir(tamanho, caminho)
        sobra = "document.documentElement.scrollWidth - document.documentElement.clientWidth"
        assert pagina.evaluate(sobra) <= 0, caminho
    etapas = pagina.get_by_role("navigation", name="Etapas da inscrição")
    expect(etapas.get_by_text("Revisão", exact=True)).to_be_in_viewport()
    for nome in ("Seus dados e documentos", "Comprovante"):
        expect(etapas.get_by_role("listitem").filter(has_text=nome)).to_have_count(1)
