"""A chave que mostra por que cada pessoa está na posição (228, FR-13014), num navegador de verdade.

Quem esconde é a folha de estilo, e a memória é do navegador: nenhuma das duas aparece ao cliente de
teste. Aqui se prova também o que a chave **não** esconde, que é o limite dela.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from tests.fixtures.divulgacao import montar_marco, pontuar  # noqa: E402
from tests.navegador.test_jornada_da_suspensao import (  # noqa: E402
    _pagina,
    _sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def endereco(settings, gestor, api_client, manager_headers, process_payload, live_server):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    cenario = montar_marco(
        gestor, api_client, manager_headers, process_payload, seed=232, codigo="0232"
    )
    pontuar(cenario, gestor, ["90.0000", "80.0000", "80.0000"], primeiro=2321, sufixo="232")
    return live_server.url + reverse(
        "interface:ordenacao", args=[cenario["edital"].id, cenario["marco"]]
    )


def test_a_chave_mostra_esconde_e_e_lembrada(navegador, live_server, endereco):
    pagina = _pagina(navegador, live_server)
    pagina.goto(endereco)
    chave = pagina.get_by_role("switch", name="Mostrar por que cada pessoa está na posição")
    motivo = pagina.get_by_role("columnheader", name="Por que nesta posição")

    expect(chave).not_to_be_checked()
    expect(motivo).to_be_hidden()
    expect(pagina.get_by_role("heading", name="Como esta ordem se forma")).to_be_visible()

    chave.press("Space")
    expect(motivo).to_be_visible()
    linha = pagina.locator("details.porque").first
    linha.locator("summary").click()
    detalhe = pagina.locator(".detalhe-da-posicao:visible")
    expect(detalhe).to_have_count(1)

    pagina.reload()
    expect(chave).to_be_checked()
    expect(motivo).to_be_visible()

    # Desligada com um detalhe aberto, o detalhe vai junto: sozinho, ficaria sem a linha que o abre.
    pagina.locator("details.porque").first.locator("summary").click()
    chave.click()
    expect(motivo).to_be_hidden()
    expect(detalhe).to_have_count(0)
    pagina.reload()
    expect(chave).not_to_be_checked()

    assert pagina.evaluate("window.__violacoes") == []


def test_a_chave_cabe_no_celular(navegador, live_server, endereco):
    pagina = _pagina(navegador, live_server, largura=375, altura=812)
    pagina.goto(endereco)
    for _ in range(2):
        _sem_rolagem_horizontal(pagina)
        pagina.get_by_role("switch").click()
