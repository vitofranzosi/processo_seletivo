"""A página da convocação em quatro larguras, sem script e pelo teclado (214, CA-U1 a CA-U9).

`NAVEGADOR_CAPTURAS=<pasta>` grava as telas: é de onde sai a comparação com os protótipos.
"""

import os
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from tests.fixtures import jornada_do_convocado as jornada  # noqa: E402
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    CELULAR,
    Tela,
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)

LARGURAS = {
    320: {"width": 320, "height": 568},
    375: CELULAR,
    768: {"width": 768, "height": 1024},
    1280: {"width": 1280, "height": 900},
}
#: (cenário, o rótulo da ação principal ou `None`)
CASOS = {
    # Com canal cadastrado, o próximo passo é perguntar, e o Edital é link (FR-11820).
    "externo": None,
    "externo-vencido": None,
    "externo-aceito": None,
    "externo-encerrado": None,
    # A comissão disse como atender (Entrega C).
    "orientada": None,
    "orientada-vencida": None,
    "orientada-docs": "Ver o que preciso fazer",
    "nada-a-fazer": None,
    "nada-a-fazer-vencida": None,
    "B": "Preencher o Requerimento de Matrícula",
    "B2": None,
    "F": "Ver o que preciso fazer",
    "H": None,
    "G": None,
    "I1": None,
    "K": "Ver o que preciso fazer",
}


@pytest.fixture
def tela(navegador, live_server, settings, request, raiz_de_arquivos):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.PORTAL_ATENDIMENTO = "selecao@exemplo.test"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


@pytest.mark.parametrize("letra", CASOS)
def test_a_pagina_nas_quatro_larguras(tela, fx, letra):
    cenario = jornada.montar(letra, fx)
    saida = os.getenv("NAVEGADOR_CAPTURAS")
    with cenario.relogio():
        for largura, medida in LARGURAS.items():
            pagina = tela.candidato(cenario.pessoa, viewport=medida)
            pagina.goto(tela.servidor.url + reverse("portal:convocacao", args=[cenario.pessoa.id]))
            expect(pagina.get_by_role("heading", level=1)).to_be_visible()
            sem_rolagem_horizontal(pagina)
            chamada = pagina.locator(".chamada-da-convocacao")
            acoes = chamada.locator("a.principal")
            rotulo = CASOS[letra]
            expect(acoes).to_have_count(1 if rotulo else 0)
            if largura == 375:
                # A ação é o título: ela se lê sem rolar, com botão ou sem (UX-3401, UX-3409).
                titulo = chamada.locator("#o-que-fazer-titulo").bounding_box()
                assert titulo["y"] + titulo["height"] <= CELULAR["height"], titulo
            if rotulo:
                expect(acoes).to_have_text(rotulo)
                if largura == 375:
                    caixa = acoes.bounding_box()
                    assert caixa["y"] + caixa["height"] <= CELULAR["height"], caixa
            else:
                assert chamada.locator(".o-que-fazer a").count() >= 1
            passos = pagina.locator(".passos-da-convocacao li")
            expect(passos).to_have_count(4)
            if saida and largura in (375, 1280):
                Path(saida).mkdir(parents=True, exist_ok=True)
                pagina.screenshot(path=str(Path(saida) / f"{letra}-{largura}.png"), full_page=True)
                if largura == 1280:
                    pagina.goto(
                        tela.servidor.url
                        + reverse("portal:acompanhamento", args=[cenario.pessoa.id])
                    )
                    pagina.screenshot(
                        path=str(Path(saida) / f"{letra}-acompanhamento.png"), full_page=True
                    )


def test_pelo_teclado_o_trecho_se_recolhe_e_o_foco_se_ve(tela, fx):
    """CA-U4: o trecho é `details` nativo, e funciona sem script."""
    cenario = jornada.montar("externo", fx)
    pagina = tela.candidato(cenario.pessoa, viewport=CELULAR)
    pagina.goto(tela.servidor.url + reverse("portal:convocacao", args=[cenario.pessoa.id]))
    trecho = pagina.locator("details.trecho-do-edital").first
    expect(trecho).to_have_attribute("open", "")
    trecho.locator("summary").focus()
    assert pagina.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none"
    pagina.keyboard.press("Enter")
    expect(trecho).not_to_have_attribute("open", "")
