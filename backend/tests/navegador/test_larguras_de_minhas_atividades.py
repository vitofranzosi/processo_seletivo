"""Minhas atividades em seis larguras, num navegador de verdade (196, T014, SC-3613, UX-1503).

A linha tem três arranjos, pela largura da lista, e não da janela (UX-1507). O que só o navegador
mede: a rolagem lateral, o texto que transborda da coluna, o alinhamento da coluna da data e as
violações da CSP. Com a presidência do C12, que tem atividades em mais de um grupo.
"""

import pytest

pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador")

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.treinamento import construcao as k  # noqa: E402
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE  # noqa: E402
from tests.fixtures.treinamento import carregar  # noqa: E402
from tests.interface.conftest import identificar  # noqa: E402
from tests.navegador.test_jornada_do_centro import OUVIR_A_CSP  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

LARGURAS = ((1440, 900), (1366, 768), (1280, 800), (1024, 768), (390, 844), (375, 812))

#: O que a página mede de si: rolagem, transbordo fora do contexto (cortado de propósito), o arranjo
#: e se a coluna da data começa no mesmo x em todas as linhas de um grupo.
MEDIR = """
(() => {
  const linhas = [...document.querySelectorAll('ul.atividades > li.atividade')];
  const transbordos = [...document.querySelectorAll('li.atividade *')].filter(
    (e) => !e.classList.contains('contexto-da-atividade') && e.scrollWidth > e.clientWidth + 1
  ).length;
  const areas = linhas.length ? getComputedStyle(linhas[0]).gridTemplateAreas : 'none';
  const primeira = document.querySelector('ul.atividades');
  const xs = new Set(
    [...(primeira ? primeira.querySelectorAll(':scope > li.atividade > .quando-da-atividade') : [])]
      .map((e) => Math.round(e.getBoundingClientRect().left))
  );
  return {
    rolagem: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    transbordos,
    linhas: linhas.length,
    arranjo: areas === 'none' ? 'cinco' : (areas.includes('"oque oque"') ? 'empilhado' : 'quatro'),
    alinhada: xs.size <= 1,
  };
})()
"""


@pytest.fixture
def c12(settings, raiz_de_arquivos):
    settings.CENARIOS_DE_TREINAMENTO = True
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    saida = carregar("C12", autoridade=str(AUTORIDADE_DA_SUITE))
    assert "C12  CRIADO" in saida, saida


def _sessao(live_server):
    cliente = Client()
    identificar(cliente, k.PRESIDENCIA, [])
    return {
        "name": "sessionid",
        "value": cliente.cookies["sessionid"].value,
        "url": live_server.url,
    }


@pytest.mark.parametrize(("largura", "altura"), LARGURAS)
def test_sem_rolagem_nem_transbordo_e_com_a_data_alinhada(
    navegador, live_server, c12, largura, altura
):
    contexto = navegador.new_context(viewport={"width": largura, "height": altura}, locale="pt-BR")
    contexto.add_cookies([_sessao(live_server)])
    contexto.add_init_script(OUVIR_A_CSP)
    pagina = contexto.new_page()
    pagina.goto(live_server.url + reverse("interface:minhas-etapas"))

    medida = pagina.evaluate(MEDIR)
    assert medida["linhas"], "a presidência do C12 tem atividades"
    assert not medida["rolagem"], medida
    assert medida["transbordos"] == 0, medida
    if medida["arranjo"] != "empilhado":
        assert medida["alinhada"], medida
    if largura <= 390:
        assert medida["arranjo"] == "empilhado", medida
    assert pagina.evaluate("window.__violacoes") == []
    contexto.close()
