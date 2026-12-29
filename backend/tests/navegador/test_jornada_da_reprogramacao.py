"""Reprogramar o Cronograma no navegador (244): do Edital antigo ao novo, desistir e o celular.

O que só o navegador mostra: a tecla Enter, o preenchimento guardado do passo Cronograma, que não
pode voltar com as datas antigas, a largura de 375 px e a tela sem JavaScript.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from processo_seletivo.shared.tempo import ZONA  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402
from tests.importacao.conftest import (  # noqa: E402, F401
    criador,
    edital_vazio,
    elaborador,
    importar,
)
from tests.interface.conftest import seletor_ligado  # noqa: E402, F401
from tests.interface.test_reprogramar_cronograma import (  # noqa: E402
    abertura,
    diferencas,
    extracao,
    linhas,
    retrato,
)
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


def abrir(tela, edital, rota, *partes, viewport=DESKTOP):
    pagina = tela.gestao("ana.elaboradora", ["elaborador"], viewport=viewport)
    pagina.goto(tela.servidor.url + reverse(f"interface:{rota}", args=[edital.id, *partes]))
    return pagina


def nova_data(pagina, data):
    pagina.get_by_label("Nova data").fill(data)
    pagina.get_by_role("button", name="Calcular as datas").click()
    expect(pagina.locator(".datas-reprogramadas")).to_be_visible()


@pytest.mark.parametrize("viewport", [DESKTOP, CELULAR], ids=["1280", "375"])
def test_da_edicao_passada_a_nova(tela, edital_vazio, elaborador, viewport):  # noqa: F811
    importar(edital_vazio, elaborador, extracao("154-2025"))
    pagina = abrir(tela, edital_vazio, "compor-etapa", "cronograma", viewport=viewport)
    tela.capturar(pagina, "cronograma-antes")
    # Um cartão mexido e não salvo fica guardado neste navegador, com a data antiga.
    pagina.get_by_label("Onde acontece").first.fill("Auditório")
    pagina.wait_for_function("() => Object.keys(localStorage).some(c => c.includes('cronograma'))")
    pagina.get_by_role("link", name="Reprogramar o Cronograma").click()
    expect(pagina.get_by_role("heading", name="Reprogramar o Cronograma")).to_be_visible()

    # Enter no campo da data calcula; nunca grava.
    antes = retrato()
    pagina.get_by_label("Nova data").fill("2027-03-01")
    pagina.get_by_label("Nova data").press("Enter")
    expect(pagina.get_by_role("status")).to_contain_text("65 semanas exatas")
    pagina.get_by_label("Novo término de Período de envio de recursos").first.fill("2027-04-22")
    pagina.get_by_label("Novo término de Período de envio de recursos").first.press("Enter")
    expect(pagina.get_by_text("mudada por você", exact=True)).to_have_count(1)
    assert diferencas(antes, retrato()) == ({}, set(), set())
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "previa")

    pagina.get_by_role("button", name="Gravar estas datas no rascunho").click()
    expect(pagina.get_by_text("Rascunho salvo — Cronograma.")).to_be_visible()
    expect(pagina.get_by_text("Há preenchimento não enviado neste navegador")).to_have_count(0)
    tela.capturar(pagina, "cronograma-depois")
    assert abertura(edital_vazio).year == 2027
    assert linhas(edital_vazio)[4]["end_at"].astimezone(ZONA).day == 22


def test_desistir_nao_muda_nada(tela, edital_vazio, elaborador):  # noqa: F811
    importar(edital_vazio, elaborador, extracao("154-2025"))
    pagina = abrir(tela, edital_vazio, "reprogramar-cronograma")
    antes = retrato()
    nova_data(pagina, "2027-03-01")
    pagina.get_by_role("link", name="Cancelar").click()
    expect(pagina.get_by_role("heading", name="Cronograma", exact=True)).to_be_visible()
    assert diferencas(antes, retrato()) == ({}, set(), set())


def test_o_ano_errado_do_documento(tela, edital_vazio, elaborador):  # noqa: F811
    importar(edital_vazio, elaborador, extracao("028-2026"))
    pagina = abrir(tela, edital_vazio, "reprogramar-cronograma")
    pagina.get_by_label("Nova data").fill("2027-04-06")
    pagina.get_by_role("button", name="Calcular as datas").click()
    expect(
        pagina.get_by_text("Diga se a data atual está certa ou informe a correta.")
    ).to_be_visible()
    tela.capturar(pagina, "partida-suspeita")
    pagina.get_by_label("A data correta era").check()
    pagina.get_by_label("Data atual correta").fill("2026-04-07")
    pagina.get_by_role("button", name="Calcular as datas").click()
    expect(pagina.get_by_role("status")).to_contain_text("364 dias")
    expect(pagina.get_by_text("longe dos Eventos vizinhos")).to_have_count(1)
    tela.capturar(pagina, "partida-corrigida")
    pagina.get_by_role("button", name="Gravar estas datas no rascunho").click()
    expect(pagina.get_by_text("Rascunho salvo — Cronograma.")).to_be_visible()
    assert abertura(edital_vazio).year == 2027


def test_da_importacao_a_reprogramacao(tela, edital_vazio):  # noqa: F811
    """A escolha na conferência, com "manter" marcado até a pessoa trocar."""
    pagina = abrir(tela, edital_vazio, "importar")
    pagina.get_by_label("Arquivo de configuração").set_input_files(
        {"name": "edital.json", "mimeType": "application/json", "buffer": extracao("069-2026")}
    )
    pagina.get_by_role("button", name="Conferir o arquivo").click()
    if pagina.get_by_role("button", name="Aplicar as decisões e conferir de novo").count():
        pagina.locator("#atalho-hora-inicio").fill("08:00")
        pagina.locator("#atalho-hora-fim").fill("18:00")
        for escolha in pagina.locator(".lista-de-decisoes select").all():
            escolha.select_option(index=1)
        pagina.get_by_role("button", name="Aplicar as decisões e conferir de novo").click()
    expect(pagina.get_by_label("Manter as datas do arquivo")).to_be_checked()
    pagina.get_by_label("É uma nova edição").check()
    tela.capturar(pagina, "pergunta-na-importacao")
    pagina.get_by_role("button", name="Importar para o rascunho").click()
    expect(pagina.get_by_role("heading", name="Reprogramar o Cronograma")).to_be_visible()
    assert abertura(edital_vazio).year == 2026
