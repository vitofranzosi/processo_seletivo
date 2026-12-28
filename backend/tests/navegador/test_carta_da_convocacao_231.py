"""A carta da convocação no navegador (231): o que é do layout e o que é da aba.

O que o servidor decide está em `tests/interface/test_carta_da_convocacao.py`.
"""

import os
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from processo_seletivo.shared import correio  # noqa: E402
from tests.fixtures import jornada_do_convocado as jornada  # noqa: E402
from tests.navegador.test_jornada_da_conferencia_215 import (  # noqa: E402, F401
    COMPUTADOR,
    NO_GPS,
    abrir_a_conferencia,
    montar,
)
from tests.navegador.test_jornada_da_convocacao_121 import fx, tela  # noqa: E402, F401
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)
from tests.unit.test_apresentacao_dos_emails import MENSAGENS  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)


def capturar(pagina, nome):
    if pasta := os.environ.get("NAVEGADOR_CAPTURAS"):
        pagina.screenshot(path=str(Path(pasta) / f"231-{nome}.png"), full_page=True)


@pytest.mark.parametrize("largura", [320, 375, 1280])
def test_o_painel_nao_tira_o_prazo_da_primeira_tela(tela, fx, largura):  # noqa: F811
    """FR-13312, FR-13313, SC-6901."""
    cenario = jornada.montar("C1", fx)
    pagina = tela.candidato(
        cenario.pessoa, viewport={"width": largura, "height": 812}, reduced_motion="reduce"
    )
    pagina.goto(tela.servidor.url + f"/selecoes/inscricoes/{cenario.pessoa.id}/convocacao")
    capturar(pagina, f"painel-{largura}")

    assert pagina.locator(".painel-da-convocacao h1").is_visible()
    prazo = pagina.locator(".data-do-prazo").bounding_box()
    assert prazo["y"] + prazo["height"] <= 812
    sem_rolagem_horizontal(pagina)
    desenho = pagina.locator(".caminho-do-painel")
    assert desenho.is_visible() is (largura == 1280)
    parado = "e => getComputedStyle(e).animationName"
    assert pagina.locator(".caminho-do-painel path").evaluate(parado) == "none"


def test_a_previa_abre_noutra_aba_e_a_conferencia_fica(tela, montar):  # noqa: F811
    """FR-13321, D-006: com o estilo da mensagem, e sem sair da conferência."""
    pagina = tela.gestao("carlos", ["gestor"], viewport=COMPUTADOR)
    abrir_a_conferencia(tela, pagina, montar())
    assert not pagina.get_by_text("Ler o e-mail").is_visible(), "o lugar ainda não foi dito"
    pagina.get_by_label(NO_GPS).check()
    pagina.get_by_text("Ler o e-mail").click()
    capturar(pagina, "conferencia")
    with pagina.context.expect_page() as aberta:
        pagina.get_by_role("button", name="Ver o e-mail como ele chega").click()
    email = aberta.value
    email.wait_for_load_state()
    capturar(email, "previa")

    titulo = email.get_by_role("heading", name="Parabéns!")
    assert titulo.evaluate("e => getComputedStyle(e).color") == "rgb(11, 90, 42)"
    assert pagina.locator("form.conferencia-da-convocacao").is_visible()


def test_nenhum_email_passa_da_largura_do_celular(tela):  # noqa: F811
    """FR-13307, SC-6901."""
    pagina = tela.sem_sessao()
    for largura in (375, 320):
        pagina.set_viewport_size({"width": largura, "height": 812})
        for nome, compor in MENSAGENS.items():
            pagina.set_content(compor().html)
            medida = pagina.evaluate("document.documentElement.scrollWidth")
            assert medida <= largura, f"{nome}: {medida} em {largura}"


def test_o_prazo_da_carta_cabe_na_primeira_tela(tela):  # noqa: F811
    """SC-6901."""
    pagina = tela.sem_sessao()
    pagina.set_viewport_size({"width": 375, "height": 812})
    pagina.set_content(MENSAGENS["carta"]().html)
    prazo = pagina.get_by_text("Prazo para atender:").bounding_box()
    assert prazo["y"] + prazo["height"] <= 812
    assert correio.ESTILOS["carta-titulo"] in MENSAGENS["carta"]().html
