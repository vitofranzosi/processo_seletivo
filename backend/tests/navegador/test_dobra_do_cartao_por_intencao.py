"""A primeira dobra do cartão "Precisa fazer outra coisa?" (198, UX-1701), num navegador de verdade.

**Preparado, e não decidido** (revisão do #661). A UX-1701 pede o cartão na primeira dobra a
1440 × 900; o plano (R-011) o pôs abaixo de "O que fazer agora", na mesma coluna, "a confirmar na
validação". No C13, como quem elabora, a primeira linha do cartão cai logo abaixo da dobra. O lugar
é decisão do usuário: até ela, o caso fica marcado como falha esperada, **estrita** — o dia em que
o layout mudar e a linha subir, a marca acusa, e sai junto com a decisão.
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

LARGURA, ALTURA = 1440, 900


@pytest.fixture
def c13(settings, raiz_de_arquivos):
    settings.CENARIOS_DE_TREINAMENTO = True
    settings.SORTEIO_FONTE_DE_DEMONSTRACAO = True
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    saida = carregar("C13", autoridade=str(AUTORIDADE_DA_SUITE))
    assert "C13  CRIADO" in saida, saida
    manifesto = CenarioDeTreinamento.objects.get(codigo="C13")
    return Edital.objects.get(processo=manifesto.processo)


@pytest.mark.xfail(
    strict=True,
    reason="UX-1701 × R-011: o lugar do cartão na dobra espera a decisão do usuário (#661)",
)
def test_a_primeira_linha_do_cartao_na_primeira_dobra(navegador, live_server, c13):
    cliente = Client()
    identificar(cliente, k.ELABORACAO, ["elaborador"])
    contexto = navegador.new_context(viewport={"width": LARGURA, "height": ALTURA}, locale="pt-BR")
    contexto.add_cookies(
        [{"name": "sessionid", "value": cliente.cookies["sessionid"].value, "url": live_server.url}]
    )
    pagina = contexto.new_page()
    pagina.goto(live_server.url + reverse("interface:detalhe", args=[c13.id]))

    caixa = pagina.locator("#outra-coisa a").first.bounding_box()

    assert caixa is not None
    assert caixa["y"] + caixa["height"] <= ALTURA, caixa
