"""O Centro de Controle num navegador de verdade, no C06 da `134` (136, SC-1470, SC-1477, FR-4747).

O que só o navegador mede — e que o cliente de teste não vê:

- **a primeira dobra**: a 1440 × 900, "Onde estamos", o mapa e a ação em destaque aparecem sem rolar
  (a tarefa 1 e a 2 da validação com operadores);
- **a tela estreita**: a 375 px, nada rola na horizontal;
- **a CSP**: nenhuma violação, que no servidor não deixa rastro — a única pista é o navegador;
- **o teclado**: o Tab percorre o mapa antes das providências, na ordem visual;
- **as duas colunas** (262), no C11: as ações e "Precisa fazer outra coisa?" lado a lado, e a fase
  só quando a pessoa a escolhe;
- **o atalho** (262, UX-5101): no celular, o caminho até as ações está na primeira tela.

É inspeção automatizada, e não teste com pessoas: a validação com operadores é do plano de produção
do estudo, e fica para a homologação.
"""

import pytest

pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador")

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.processos.models import Edital  # noqa: E402
from processo_seletivo.treinamento import construcao as k  # noqa: E402
from processo_seletivo.treinamento.models import CenarioDeTreinamento  # noqa: E402
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE  # noqa: E402
from tests.fixtures.treinamento import carregar  # noqa: E402
from tests.interface.conftest import identificar  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

#: Registra toda violação da CSP antes de qualquer script da página.
OUVIR_A_CSP = """
window.__violacoes = [];
document.addEventListener('securitypolicyviolation', (e) => {
  window.__violacoes.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline'));
});
"""


def edital_do_cenario(codigo, settings):
    settings.CENARIOS_DE_TREINAMENTO = True
    settings.SORTEIO_FONTE_DE_DEMONSTRACAO = True
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    saida = carregar(codigo, autoridade=str(AUTORIDADE_DA_SUITE))
    assert f"{codigo}  CRIADO" in saida, saida
    manifesto = CenarioDeTreinamento.objects.get(codigo=codigo)
    return Edital.objects.get(processo=manifesto.processo)


@pytest.fixture
def c06(settings, raiz_de_arquivos):
    return edital_do_cenario("C06", settings)


@pytest.fixture
def c11(settings, raiz_de_arquivos):
    return edital_do_cenario("C11", settings)


def sessao_da_presidencia(live_server):
    """A identidade pelo seletor, num cliente, e o cookie dela levado ao navegador."""
    cliente = Client()
    identificar(cliente, k.PRESIDENCIA, [])
    return {
        "name": "sessionid",
        "value": cliente.cookies["sessionid"].value,
        "url": live_server.url,
    }


def abrir(navegador, live_server, edital, largura, altura=900):
    contexto = navegador.new_context(viewport={"width": largura, "height": altura}, locale="pt-BR")
    contexto.add_cookies([sessao_da_presidencia(live_server)])
    contexto.add_init_script(OUVIR_A_CSP)
    pagina = contexto.new_page()
    pagina.goto(live_server.url + reverse("interface:detalhe", args=[edital.id]))
    return pagina


def na_primeira_dobra(pagina, seletor, altura=900):
    caixa = pagina.locator(seletor).first.bounding_box()
    assert caixa is not None, seletor
    return caixa["y"] < altura and caixa["height"] > 0


def test_o_c06_na_primeira_dobra_sem_rolagem_e_sem_violacao(navegador, live_server, c06):
    pagina = abrir(navegador, live_server, c06, 1440)

    assert pagina.get_by_text("Onde estamos").is_visible()
    assert na_primeira_dobra(pagina, ".cc-onde")
    assert na_primeira_dobra(pagina, ".cc-mapa")
    assert na_primeira_dobra(pagina, ".cc-destaque")
    assert "Congelar a relação" in pagina.locator(".cc-destaque").inner_text()
    assert pagina.evaluate("window.__violacoes") == []

    estreita = abrir(navegador, live_server, c06, 375, 812)
    largura = estreita.evaluate(
        "[document.documentElement.scrollWidth, document.documentElement.clientWidth]"
    )
    assert largura[0] <= largura[1], largura
    assert estreita.evaluate("window.__violacoes") == []


def test_o_tab_percorre_o_mapa_antes_das_providencias(navegador, live_server, c06):
    """FR-4747: a ordem do teclado é a ordem visual."""
    pagina = abrir(navegador, live_server, c06, 1440)
    pagina.locator("h1").click()
    paradas = []
    for _ in range(40):
        pagina.keyboard.press("Tab")
        paradas.append(
            pagina.evaluate(
                "(() => { const e = document.activeElement;"
                " if (!e || !e.closest('main')) return '';"
                " if (e.closest('.cc-mapa')) return 'mapa';"
                " if (e.closest('.cc-agora')) return 'agora';"
                " return 'outro'; })()"
            )
        )
        if "agora" in paradas:
            break
    assert "mapa" in paradas and "agora" in paradas, paradas
    assert paradas.index("mapa") < paradas.index("agora"), paradas


def test_as_acoes_e_a_outra_coisa_lado_a_lado_e_a_fase_sob_demanda(navegador, live_server, c11):
    """262, FR-16600, FR-16602: o detalhe só vem quando a pessoa escolhe a fase no mapa."""
    pagina = abrir(navegador, live_server, c11, 1366)

    agora = pagina.locator(".cc-agora").bounding_box()
    outra = pagina.locator("#outra-coisa").bounding_box()
    assert outra["x"] > agora["x"] + agora["width"] and outra["y"] == agora["y"]
    assert na_primeira_dobra(pagina, "#outra-coisa")
    assert not pagina.locator(".cc-atalho").is_visible(), "na tela larga, as ações já estão à vista"
    assert pagina.locator("#detalhe-da-fase").count() == 0

    pagina.locator('.cc-fase[data-fase="convocacao"] a').click()
    pagina.wait_for_url("**fase=convocacao**")
    assert "Convocação" in pagina.locator("#detalhe-titulo").inner_text()
    assert pagina.locator('.cc-mapa [aria-current="true"]').count() == 1
    # A ordem do teclado continua a visual: as ações, a outra coisa, e só então a fase.
    assert pagina.evaluate(
        """[...document.querySelectorAll('.cc-grade > .cc-agora, #detalhe-da-fase, #outra-coisa')]
           .map((e) => e.id || 'agora')"""
    ) == ["agora", "outra-coisa", "detalhe-da-fase"]
    assert pagina.evaluate("window.__violacoes") == []


def test_no_celular_o_atalho_esta_na_primeira_tela_e_leva_as_acoes(navegador, live_server, c11):
    """262, UX-5101, SC-9601: o mapa vem antes das ações, e o atalho é o caminho até elas."""
    pagina = abrir(navegador, live_server, c11, 390, 844)

    atalho = pagina.locator(".cc-atalho a")
    assert atalho.is_visible() and na_primeira_dobra(pagina, ".cc-atalho", 844)
    assert "Ir para as suas" in atalho.inner_text()
    atalho.click()
    pagina.wait_for_function(
        "document.querySelector('#agora-titulo').getBoundingClientRect().y < 80"
    )
    assert pagina.evaluate("window.__violacoes") == []
