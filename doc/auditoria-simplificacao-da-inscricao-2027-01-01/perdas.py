"""O que a pessoa perde, ou repete, sem querer (não é teste da suíte).

Cada caso faz o que alguém faria no celular e anota o que sobrou. Copie, com `medir_jornada.py`
como `test_zz_medir.py`, para `backend/tests/navegador/test_zz_perdas.py`, e rode com
`PERDAS_SAIDA=<arquivo>`.
"""

import os
import re

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from processo_seletivo.inscricoes.models import DocumentoSubmetido  # noqa: E402
from tests.fixtures.candidato import pdf  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR  # noqa: E402
from tests.navegador.test_zz_medir import Mao, edital, inscrever, preparar, tela, vaga  # noqa: F401,E402

pytestmark = pytest.mark.django_db(transaction=True)
ARQUIVO = {"name": "documento.pdf", "mimeType": "application/pdf"}


def anotar(caso, resultado):
    with open(os.environ["PERDAS_SAIDA"], "a") as saida:
        saida.write(f"{caso}: {resultado}\n")


@pytest.fixture
def aberta(tela, edital):  # noqa: F811
    """Uma pessoa nova com a inscrição aberta, na vaga de dois documentos."""
    pessoa = Pessoa(edital)
    pagina = preparar(tela, edital, pessoa, "primeiro acesso", CELULAR)
    pagina.goto(f"{tela.servidor.url}/selecoes/{edital.id}/")
    inscrever(Mao(pagina), edital, pessoa, vaga(2))
    with pagina.expect_navigation():
        pagina.locator("#modalidade").select_option(index=1)
    return pagina


def pendentes(pagina):
    return pagina.locator("#documentos form[data-envio]:not(details form)")


def escolher(pagina, n=0, **outro):
    pendentes(pagina).nth(n).locator("input[type=file]").set_input_files(
        {**ARQUIVO, "buffer": pdf().read(), **outro}
    )


def anexar(pagina, n=0):
    faltam = pendentes(pagina).count()
    pendentes(pagina).nth(n).get_by_role("button", name="Anexar").click()
    expect(pendentes(pagina)).to_have_count(faltam - 1)


def test_telefone_digitado_e_pagina_recarregada(aberta):
    """O celular descarta a página enquanto a pessoa procura o arquivo noutro aplicativo."""
    aberta.locator("#telefone").fill("(27) 99999-0000")
    escolher(aberta)
    anexar(aberta)
    aberta.reload()
    anotar(
        "telefone digitado, documento anexado, recarregou",
        aberta.locator("#telefone").input_value() or "PERDEU",
    )


def test_dois_escolhidos_e_um_anexado(aberta):
    escolher(aberta, 0)
    escolher(aberta, 1)
    antes = aberta.locator("[data-nome-do-arquivo].escolhido").count()
    anexar(aberta, 0)
    depois = aberta.locator("[data-nome-do-arquivo].escolhido").count()
    avisos = aberta.locator("#documentos [role=alert]").count()
    anotar(
        "escolheu dois, anexou o primeiro",
        f"escolhidos antes {antes}, depois {depois}, avisos {avisos}",
    )


def test_escolheu_e_nao_anexou(aberta):
    aberta.locator("#telefone").fill("(27) 99999-0000")
    escolher(aberta, 0)
    escolher(aberta, 1)
    aberta.get_by_role("button", name="Revisar inscrição").click()
    aberta.wait_for_load_state()
    titulo = aberta.get_by_role("heading", level=1).inner_text()
    recusas = " | ".join(
        " ".join(t.split()) for t in aberta.locator("[role=alert]").all_inner_texts()
    )
    anotar(
        "escolheu dois e tocou em Revisar",
        f"foi para «{titulo}»; guardados {DocumentoSubmetido.objects.count()}; diz: {recusas}",
    )


def test_foto_em_vez_de_pdf(aberta):
    campo = pendentes(aberta).first.locator("input[type=file]")
    aceita = campo.get_attribute("accept")
    escolher(
        aberta, 0, name="foto.jpg", mimeType="image/jpeg", buffer=b"\xff\xd8\xff\xe0" + b"0" * 2000
    )
    pendentes(aberta).first.get_by_role("button", name="Anexar").click()
    recusa = aberta.locator("#documentos [role=alert]").first
    expect(recusa).to_be_visible()
    anotar(
        "anexou uma foto",
        f"o campo só oferece {aceita}; diz: {' '.join(recusa.inner_text().split())}",
    )


def test_foco_depois_de_anexar(aberta):
    escolher(aberta)
    pendentes(aberta).first.get_by_role("button", name="Anexar").focus()
    aberta.keyboard.press("Enter")
    expect(pendentes(aberta)).to_have_count(1)
    onde = aberta.evaluate(
        "document.activeElement.tagName + ' ' + (document.activeElement.id || '')"
    )
    anotar("foco depois de anexar pelo teclado", onde)


def test_codigo_colado_nao_entra_sozinho(tela, edital):  # noqa: F811
    pessoa = Pessoa(edital)
    pagina = preparar(tela, edital, pessoa, "primeiro acesso", CELULAR)
    pagina.goto(f"{tela.servidor.url}/selecoes/{edital.id}/")
    pagina.locator(f'form[action$="/vagas/{vaga(2)}/inscrever"] button').click()
    pagina.get_by_label("Seu e-mail").fill(pessoa.email)
    pagina.get_by_role("button", name="Receber código de acesso").click()
    pagina.wait_for_url("**/acesso/codigo")
    pagina.reload()
    texto = pagina.locator("main").inner_text()
    anotar(
        "voltou do aplicativo de e-mail",
        "a tela do código continua" if "seis dígitos" in texto else "PERDEU",
    )
    anotar("palavras na tela do código", len(re.findall(r"\w+", texto)))


def test_palavras_e_rolagem(aberta):
    def medir(nome):
        palavras = len(re.findall(r"\w+", aberta.locator("main").inner_text()))
        altura = aberta.evaluate("document.documentElement.scrollHeight / window.innerHeight")
        anotar(f"{nome}, no celular", f"{palavras} palavras, {altura:.1f} telas de altura")

    medir("inscrição com dois documentos pendentes")
    for _ in range(2):
        escolher(aberta)
        anexar(aberta)
    medir("inscrição com os dois anexados")
    aberta.locator("#telefone").fill("(27) 99999-0000")
    aberta.get_by_role("button", name="Revisar inscrição").click()
    expect(aberta.get_by_role("heading", name="Revisar e enviar")).to_be_visible()
    medir("revisão")
