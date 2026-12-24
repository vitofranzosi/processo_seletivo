"""O quadro do atendimento no navegador (216): o que só o layout e o teclado provam.

Largura, altura, colunas à vista e o caminho sem o mouse. O que o servidor decide está em
`tests/interface/test_quadro_do_atendimento.py` e em `test_conferencia_do_lote.py`.
"""

from datetime import timedelta

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

from tests.fixtures import documentos_da_convocacao as d  # noqa: E402
from tests.fixtures.atendimento import (  # noqa: E402
    documentos_na_convocacao,
    semear_comunicadas,
)
from tests.fixtures.corte import MARCO  # noqa: E402
from tests.navegador.test_jornada_da_convocacao_121 import tela  # noqa: E402, F401
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)

LARGURAS = (1280, 768, 375, 320)
#: A altura da tela da convocação com 100 pessoas na auditoria de 23/12/2026 era 65 mil pixels.
TETO_DA_TELA = 6500


@pytest.fixture
def montar(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    def _montar(itens, pessoas, *, vencidas=False):
        edital = d.montar(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            documentos=documentos_na_convocacao(itens),
            prefixo="nav-216",
        )[0]
        dias = timedelta(days=-1 if vencidas else 3)
        semear_comunicadas(edital, pessoas, vencimento=timezone.now() + dias)
        return edital

    return _montar


def endereco(tela, edital, rota="convocacao"):  # noqa: F811
    return tela.servidor.url + reverse(f"interface:{rota}", args=[edital.id, MARCO])


@pytest.mark.parametrize("itens", [1, 5, 7, 11])
def test_a_relacao_cabe_em_quatro_larguras(tela, montar, itens):  # noqa: F811
    """SC-5904, UX-3705: nada rola de lado, e o próximo passo está sempre à vista."""
    edital = montar(itens, 3)
    pagina = tela.gestao("carlos", ["gestor"], viewport={"width": 1440, "height": 900})
    for largura in LARGURAS:
        pagina.set_viewport_size({"width": largura, "height": 900})
        pagina.goto(endereco(tela, edital))
        sem_rolagem_horizontal(pagina)
        linha = pagina.locator(".relacao tbody tr").first
        expect(linha).to_be_visible()
        passo = linha.locator("td").last.bounding_box()
        assert passo["x"] >= 0 and passo["x"] + passo["width"] <= largura, (itens, largura)
        tela.capturar(pagina, f"quadro-{itens}-itens-{largura}")


def test_com_cem_pessoas_a_tela_e_curta_e_a_ultima_acha_se_pela_busca(tela, montar):  # noqa: F811
    """SC-5901, SC-5902: e o cabeçalho da coluna leva a quem não enviou aquele documento."""
    edital = montar(5, 100)
    pagina = tela.gestao("carlos", ["gestor"], viewport={"width": 1440, "height": 900})
    pagina.goto(endereco(tela, edital))

    altura = pagina.evaluate("document.documentElement.scrollHeight")
    assert altura <= TETO_DA_TELA, altura
    pagina.locator(".relacao thead a").first.click()
    expect(pagina.get_by_text("100 de 100")).to_be_visible()
    pagina.get_by_label("Nome ou protocolo").fill("Candidata 99")
    pagina.keyboard.press("Enter")
    expect(pagina.locator(".relacao tbody tr")).to_have_count(1)
    expect(pagina.get_by_text("1 de 100")).to_be_visible()


def test_da_pessoa_a_proxima_so_com_o_teclado(tela, montar):  # noqa: F811
    """FR-12172, FR-12132."""
    edital = montar(2, 3)
    pagina = tela.gestao("carlos", ["gestor"], viewport={"width": 1440, "height": 900})
    pagina.goto(endereco(tela, edital))

    primeiro = pagina.locator(".relacao tbody th a").first
    nome = primeiro.inner_text()
    primeiro.focus()
    pagina.keyboard.press("Enter")
    expect(pagina.locator("h1")).to_have_text(nome)
    expect(pagina.get_by_text("Pessoa 1 de 3").first).to_be_visible()
    proxima = pagina.get_by_role("link", name="Próxima:").first
    proxima.focus()
    pagina.keyboard.press("Enter")
    expect(pagina.get_by_text("Pessoa 2 de 3").first).to_be_visible()
    expect(pagina.locator("h1")).not_to_have_text(nome)


@pytest.mark.parametrize("pessoas", [15, 50, 100])
def test_a_conferencia_do_lote_tem_o_botao_a_vista(tela, montar, pessoas):  # noqa: F811
    """SC-5903, UX-3706: na auditoria, o botão estava a 5.626 pixels da lista, com 100 pessoas."""
    edital = montar(5, pessoas, vencidas=True)
    pagina = tela.gestao("carlos", ["gestor"], viewport={"width": 1440, "height": 900})
    pagina.goto(endereco(tela, edital, "nao-atendimento-dos-vencidos"))

    expect(pagina.locator(".relacao tbody tr")).to_have_count(pessoas)
    botao = pagina.get_by_role("button", name=f"Registrar o não atendimento das {pessoas}")
    # 1280 x 640 faz as vezes da fonte mais alta: ali o painel não cabe, e o botão tem de ficar.
    for largura, altura in ((1280, 640), (1280, 800), (1440, 900)):
        pagina.set_viewport_size({"width": largura, "height": altura})
        for parte in (0, 0.5, 1):
            pagina.evaluate(f"window.scrollTo(0, {parte} * document.documentElement.scrollHeight)")
            caixa = botao.bounding_box()
            assert 0 <= caixa["y"] and caixa["y"] + caixa["height"] <= altura, (largura, parte)
    relacao = pagina.locator(".relacao").bounding_box()["height"]
    assert relacao <= 550 * max(1, pessoas / 15), relacao
    pagina.evaluate("window.scrollTo(0, 0)")
    tela.capturar(pagina, f"lote-{pessoas}")
    pagina.set_viewport_size({"width": 375, "height": 812})
    sem_rolagem_horizontal(pagina)
