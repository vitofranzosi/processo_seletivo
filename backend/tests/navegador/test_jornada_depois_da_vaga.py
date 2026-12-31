"""O texto para depois da vaga confirmada, da comissão ao celular da pessoa (241, US3).

A 1280 e a 375 px, sem rolagem horizontal e sem violação da CSP. `NAVEGADOR_CAPTURAS=<pasta>` grava
cada tela.
"""

import os
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from tests.fixtures import jornada_do_convocado  # noqa: E402
from tests.fixtures.corte import MARCO  # noqa: E402
from tests.interface.test_portal_documentos_da_convocacao import entrar_como  # noqa: E402
from tests.navegador.test_jornada_da_renuncia import (  # noqa: E402
    _cabe_na_largura,
    _da_comissao,
    _pagina,
)

pytestmark = pytest.mark.django_db(transaction=True)

PASSO = (
    "Até 10/01 você recebe por e-mail o termo de compromisso.\n\n"
    "Assine pelo gov.br e devolva em https://exemplo.test/termo."
)


@pytest.mark.parametrize("largura", [1280, 375])
def test_a_comissao_escreve_e_a_pessoa_le(
    navegador,
    live_server,
    settings,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
    largura,
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    fx = jornada_do_convocado.Montagem(gestor, api_client, manager_headers, process_payload)
    cenario = jornada_do_convocado.montar("externo-aceito", fx)
    comissao = _da_comissao(navegador, live_server, largura=largura)

    def ver(pagina, rotulo):
        _cabe_na_largura(pagina)
        assert pagina.evaluate("window.__violacoes") == []
        if pasta := os.getenv("NAVEGADOR_CAPTURAS"):
            destino = Path(pasta) / f"241-{largura}-{rotulo}.png"
            destino.parent.mkdir(parents=True, exist_ok=True)
            pagina.screenshot(path=str(destino), full_page=True)

    comissao.goto(
        live_server.url + reverse("interface:convocacao", args=[cenario.edital.id, MARCO])
    )
    ver(comissao, "1-convocacao")
    comissao.get_by_role("link", name="Escrever o que fazer depois da vaga confirmada").click()
    ver(comissao, "2-escrever")
    comissao.get_by_label("O que a pessoa precisa fazer, ou esperar").fill(PASSO)
    comissao.get_by_role("button", name="Publicar o texto").click()
    expect(comissao.get_by_text("Texto para depois da vaga confirmada publicado.")).to_be_visible()
    comissao.get_by_role("link", name="Ver ou mudar o texto").click()
    ver(comissao, "3-publicado")

    pessoa = _pagina(
        navegador, live_server, lambda c: entrar_como(c, cenario.pessoa), largura=largura
    )
    pessoa.goto(live_server.url + reverse("portal:convocacao", args=[cenario.pessoa.id]))
    expect(pessoa.get_by_role("heading", name="Orientação da comissão")).to_be_visible()
    expect(pessoa.get_by_role("link", name="https://exemplo.test/termo")).to_be_visible()
    ver(pessoa, "4-portal")
