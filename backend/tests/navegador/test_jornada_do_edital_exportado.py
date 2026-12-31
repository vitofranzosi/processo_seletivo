"""Exportar um Edital e partir do arquivo dele, no navegador (255).

O que só o navegador mostra: o arquivo baixado de verdade, a conferência desenhada **sem recarregar
a página**, com o arquivo ainda escolhido para o botão de importar (D-004, UX-4707), a política de
conteúdo sem violação e a largura de 375 px.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from processo_seletivo.auditoria.models import RegistroAuditoria  # noqa: E402
from processo_seletivo.editais.application import exportacao as servico  # noqa: E402
from processo_seletivo.editais.models.anexos import AnexoEdital  # noqa: E402
from processo_seletivo.processos.models import Edital  # noqa: E402
from tests.fixtures.modelos_de_edital import base_rica, vazio_do_cefor  # noqa: E402, F401
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402
from tests.interface.conftest import seletor_ligado  # noqa: E402, F401
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def tela(navegador, live_server, seletor_ligado, request):  # noqa: F811
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


def baixar(tela, pagina, edital, destino):
    """Da página do Edital ao arquivo no disco, pelos cliques de quem elabora."""
    pagina.goto(tela.servidor.url + reverse("interface:detalhe", args=[edital.id]))
    pagina.locator(".cc-historico > summary").click()
    pagina.get_by_role("link", name="Exportar a configuração").click()
    expect(pagina.get_by_role("heading", name="Exportar a configuração")).to_be_visible()
    tela.capturar(pagina, "exportar")
    with pagina.expect_download() as baixado:
        pagina.get_by_role("button", name="Baixar o arquivo").click()
    caminho = destino / baixado.value.suggested_filename
    baixado.value.save_as(caminho)
    return caminho


@pytest.mark.parametrize("viewport", [DESKTOP, CELULAR], ids=["1280", "375"])
def test_do_edital_ensaiado_ao_rascunho_importado(
    tela,
    base_rica,  # noqa: F811
    vazio_do_cefor,  # noqa: F811
    tmp_path,
    viewport,
):
    pagina = tela.gestao("elaboradora", ["elaborador"], viewport=viewport)
    arquivo = baixar(tela, pagina, base_rica, tmp_path)
    assert arquivo.name == f"gps-edital-{base_rica.number}-{base_rica.year}-cefor.gps"
    assert RegistroAuditoria.objects.filter(operation=servico.OPERACAO_DE_EXPORTACAO).count() == 1

    pagina.goto(
        tela.servidor.url
        + reverse("interface:compor-etapa", args=[vazio_do_cefor.id, "identificacao"])
    )
    pagina.get_by_role("link", name="Partir de um arquivo", exact=True).click()
    pagina.locator("#arquivo").set_input_files(str(arquivo))
    pagina.get_by_role("button", name="Conferir o arquivo").click()

    # A conferência chega na mesma página, e o arquivo continua escolhido.
    conferencia = pagina.locator("[data-conferido]")
    expect(conferencia).to_be_visible()
    expect(conferencia).to_contain_text("O que entra no rascunho")
    expect(conferencia).to_contain_text("(declarado no arquivo)")
    expect(pagina.get_by_text("escolha de novo o mesmo arquivo")).to_have_count(0)
    assert pagina.url.endswith(reverse("interface:importar", args=[vazio_do_cefor.id]))
    assert pagina.evaluate("document.querySelector('#arquivo').files.length") == 1
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "conferencia")
    vazio_do_cefor.refresh_from_db()
    assert not vazio_do_cefor.perfis.exists()  # conferir não grava

    pagina.get_by_role("button", name="Importar para o rascunho").click()
    expect(pagina.get_by_text("Arquivo importado para o rascunho")).to_be_visible()
    expect(pagina.get_by_text("Este Edital partiu de um arquivo exportado do GPS")).to_be_visible()
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "composicao")
    vazio_do_cefor.refresh_from_db()
    assert vazio_do_cefor.status == Edital.Status.EM_ELABORACAO
    assert vazio_do_cefor.perfis.count() == base_rica.perfis.count()
    assert AnexoEdital.objects.filter(edital=vazio_do_cefor).count() == 1

    pagina.goto(
        tela.servidor.url + reverse("interface:compor-etapa", args=[vazio_do_cefor.id, "revisao"])
    )
    expect(pagina.get_by_role("heading", name="O que mudou desde a importação")).to_be_visible()
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "revisao")


def test_trocar_o_arquivo_apaga_a_conferencia_e_o_recusado_se_explica(
    tela,
    base_rica,  # noqa: F811
    vazio_do_cefor,  # noqa: F811
    tmp_path,
):
    pagina = tela.gestao("elaboradora", ["elaborador"])
    arquivo = baixar(tela, pagina, base_rica, tmp_path)
    estragado = tmp_path / "estragado.gps"
    dados = bytearray(arquivo.read_bytes())
    # Um byte do conteúdo comprimido: o zip abre, e o conteúdo não confere ou não se lê.
    dados[len(dados) // 3] ^= 0xFF
    estragado.write_bytes(bytes(dados))

    pagina.goto(tela.servidor.url + reverse("interface:importar", args=[vazio_do_cefor.id]))
    pagina.locator("#arquivo").set_input_files(str(arquivo))
    pagina.get_by_role("button", name="Conferir o arquivo").click()
    expect(pagina.locator("[data-conferido]")).to_be_visible()

    # Outro arquivo é outra conferência: a de antes some antes de a nova chegar.
    pagina.locator("#arquivo").set_input_files(str(estragado))
    expect(pagina.locator("[data-conferido]")).to_have_count(0)
    pagina.get_by_role("button", name="Conferir o arquivo").click()
    expect(pagina.locator("[data-conferido]")).to_contain_text(
        "não pode ser importado nesta instalação"
    )
    expect(pagina.get_by_role("button", name="Importar para o rascunho")).to_have_count(0)
    tela.capturar(pagina, "recusado")
    vazio_do_cefor.refresh_from_db()
    assert not vazio_do_cefor.perfis.exists()


def test_a_escolha_da_fonte_do_sorteio_na_conferencia(
    tela,
    base_rica,  # noqa: F811
    vazio_do_cefor,  # noqa: F811
    tmp_path,
    settings,
):
    pagina = tela.gestao("elaboradora", ["elaborador"])
    arquivo = baixar(tela, pagina, base_rica, tmp_path)
    # A instalação de destino não oferece a fonte de demonstração, como a de produção.
    settings.SORTEIO_FONTE_DE_DEMONSTRACAO = False

    pagina.goto(tela.servidor.url + reverse("interface:importar", args=[vazio_do_cefor.id]))
    pagina.locator("#arquivo").set_input_files(str(arquivo))
    pagina.get_by_role("button", name="Conferir o arquivo").click()
    expect(pagina.get_by_text("Falta escolher a fonte do sorteio para importar")).to_be_visible()
    expect(pagina.get_by_role("button", name="Importar para o rascunho")).to_have_count(0)
    tela.capturar(pagina, "fonte-a-escolher")

    pagina.get_by_label("Fonte do sorteio").select_option("Loteria Federal")
    pagina.get_by_role("button", name="Conferir com esta fonte").click()
    expect(pagina.get_by_role("button", name="Importar para o rascunho")).to_be_visible()
    expect(pagina.get_by_label("Fonte do sorteio")).to_have_value("Loteria Federal")
    tela.capturar(pagina, "fonte-escolhida")
    pagina.get_by_role("button", name="Importar para o rascunho").click()
    expect(pagina.get_by_text("A fonte do sorteio foi trocada, ao importar")).to_be_visible()


def test_a_conferencia_em_pagina_inteira_fica_ao_escolher_o_arquivo_de_novo(
    tela,
    base_rica,  # noqa: F811
    vazio_do_cefor,  # noqa: F811
    tmp_path,
):
    """A revisão de código achou: seguir a instrução da página apagava a conferência e o botão.

    Sem a extensão `.gps` o script não entra, e a conferência vem em página inteira — o mesmo que
    acontece depois de vínculo expirado ou de rascunho alterado.
    """
    pagina = tela.gestao("elaboradora", ["elaborador"])
    arquivo = baixar(tela, pagina, base_rica, tmp_path)
    sem_extensao = tmp_path / "edital-ensaiado.zip"
    sem_extensao.write_bytes(arquivo.read_bytes())

    pagina.goto(tela.servidor.url + reverse("interface:importar", args=[vazio_do_cefor.id]))
    pagina.locator("#arquivo").set_input_files(str(sem_extensao))
    pagina.get_by_role("button", name="Conferir o arquivo").click()
    expect(pagina.get_by_text("escolha de novo o mesmo arquivo")).to_be_visible()
    assert pagina.evaluate("document.querySelector('#arquivo').files.length") == 0

    pagina.locator("#arquivo").set_input_files(str(sem_extensao))
    expect(pagina.locator("[data-conferido]")).to_be_visible()
    pagina.get_by_role("button", name="Importar para o rascunho").click()

    expect(pagina.get_by_text("Arquivo importado para o rascunho")).to_be_visible()
    vazio_do_cefor.refresh_from_db()
    assert vazio_do_cefor.perfis.count() == base_rica.perfis.count()


def test_a_porta_que_fechou_nao_e_dita_como_falha_de_conexao(
    tela,
    base_rica,  # noqa: F811
    vazio_do_cefor,  # noqa: F811
    tmp_path,
):
    """Com a página aberta, o rascunho recebe o conteúdo por outra aba: conferir de novo é 404.

    O script entregava toda resposta que não fosse 2xx como "o GPS não recebeu o arquivo". Agora a
    resposta que não é o pedaço da conferência segue pelo envio comum, que mostra a página.
    """
    pagina = tela.gestao("elaboradora", ["elaborador"])
    arquivo = baixar(tela, pagina, base_rica, tmp_path)
    pagina.goto(tela.servidor.url + reverse("interface:importar", args=[vazio_do_cefor.id]))
    pagina.locator("#arquivo").set_input_files(str(arquivo))
    pagina.get_by_role("button", name="Conferir o arquivo").click()
    expect(pagina.locator("[data-conferido]")).to_be_visible()

    outra = tela.gestao("elaboradora", ["elaborador"])
    outra.goto(tela.servidor.url + reverse("interface:importar", args=[vazio_do_cefor.id]))
    outra.locator("#arquivo").set_input_files(str(arquivo))
    outra.get_by_role("button", name="Conferir o arquivo").click()
    outra.get_by_role("button", name="Importar para o rascunho").click()
    expect(outra.get_by_text("Arquivo importado para o rascunho")).to_be_visible()

    with pagina.expect_navigation():
        pagina.get_by_role("button", name="Conferir o arquivo").click()

    expect(pagina.locator("[data-falha-do-envio]")).to_have_count(0)
    expect(pagina.locator("[data-conferido]")).to_have_count(0)
    assert RegistroAuditoria.objects.filter(operation=servico.OPERACAO_DE_IMPORTACAO).count() == 1
