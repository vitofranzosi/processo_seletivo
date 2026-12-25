"""A marca do GPS a 320 px com a fonte do navegador a 150 % (WCAG 1.4.10; `doc/marca-do-gps.md`).

A logo cresce com a fonte e fica ao lado de um texto: no portal, os dois numa linha só fizeram a
página rolar na horizontal, e só no CI, onde a fonte do sistema é mais larga que a do macOS. Por
isso o caso troca a fonte por uma larga. Mede a rolagem, e não as caixas: o texto que vaza da caixa
não a alarga.
"""

from types import SimpleNamespace

import pytest
from django.urls import reverse

pytest.importorskip("playwright")

from tests.fixtures.tela_do_navegador import Tela  # noqa: E402

ESTREITA = {"width": 320, "height": 700}
AMPLIADA = """() => {
  document.documentElement.style.fontSize = '150%';
  document.body.style.fontFamily = 'Verdana, "DejaVu Sans", sans-serif';
}"""
# Só a moldura: o que cada tela põe dentro do `main` é medido pelos casos dela.
SEM_O_CONTEUDO = "() => document.querySelectorAll('main > *').forEach(e => e.remove())"


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("moldura", ["visitante", "candidato", "acesso", "gestao"])
def test_a_marca_cabe_na_tela_estreita_com_a_fonte_ampliada(
    navegador, live_server, settings, request, moldura
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    tela = Tela(navegador, live_server, request.node.name)
    rota = {"acesso": "interface:identificar", "gestao": "interface:lista"}.get(
        moldura, "portal:vitrine"
    )
    try:
        if moldura == "gestao":
            pagina = tela.gestao("gestora", ["gestor"], viewport=ESTREITA)
        else:
            # A sessão do candidato só lê a identidade da inscrição; sem ela, é a do visitante.
            pagina = tela.candidato(SimpleNamespace(identity_subject="cand:marca"), ESTREITA)
            if moldura != "candidato":
                pagina.context.clear_cookies()
        pagina.goto(live_server.url + reverse(rota))
        assert pagina.get_by_role("button", name="Sair").count() == (moldura == "candidato")
        pagina.evaluate(AMPLIADA)
        pagina.evaluate(SEM_O_CONTEUDO)
        assert pagina.evaluate("document.documentElement.scrollWidth") <= ESTREITA["width"]
    finally:
        tela.fechar()
