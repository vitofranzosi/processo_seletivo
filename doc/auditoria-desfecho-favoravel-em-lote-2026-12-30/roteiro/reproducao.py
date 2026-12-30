import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pytest
from django.urls import reverse
from tests.navegador.conftest import *  # noqa
from tests.navegador.test_jornada_da_convocacao_121 import tela  # noqa
from tests.fixtures.corte import MARCO
from comum import *
pytestmark = pytest.mark.django_db(transaction=True)

def test_print(tela, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    edital, gente = certame(gestor, api_client, manager_headers, process_payload, 5)
    convs = convocar(edital, gestor, 5)
    print("CONVOCADAS", len(convs))
    for p in gente:
        enviar(p, convs[p.id], REQ_DOC, IDENT)
    for p in gente:
        conformar(gestor, convs[p.id], REQ_DOC, IDENT)
    pg = tela.gestao("carlos", ["gestor"], viewport={"width": 1473, "height": 1177})
    base = tela.servidor.url + reverse("interface:convocacao", args=[edital.id, MARCO])
    pg.goto(base + "?passo=pronta"); 
    print(pg.locator("section[aria-labelledby=chamadas]").inner_text())
    pg.locator("section[aria-labelledby=chamadas]").screenshot(path=os.environ["CAP"] + "/01-reproducao.png")
    pg.goto(base); pg.screenshot(path=os.environ["CAP"] + "/02-tela-inteira.png", full_page=True)
    # o desfecho, uma pessoa
    cliques = 0
    pg.goto(base + "?passo=pronta")
    pg.get_by_role("link", name="Registrar desfecho").first.click(); cliques += 1
    pg.wait_for_load_state(); pg.screenshot(path=os.environ["CAP"] + "/03-pessoa.png", full_page=True)
    sel = pg.locator("select[name=especie]").first
    print("OPCOES", sel.locator("option").all_inner_texts())
    sel.select_option("ACEITE"); cliques += 2
    pg.locator("textarea[name=fundamento]").first.fill("Documentação conferida e conforme."); 
    pg.locator("form.confirmar button:has-text('Registrar desfecho')").first.click(); cliques += 2
    pg.wait_for_load_state(); pg.screenshot(path=os.environ["CAP"] + "/04-conferencia.png", full_page=True)
    print("CONF", pg.locator("#conferir-o-texto").inner_text())
    pg.locator("button[value=confirmar]").first.click(); cliques += 1
    pg.wait_for_load_state(); pg.screenshot(path=os.environ["CAP"] + "/05-depois.png", full_page=True)
    print("DEPOIS", pg.url, pg.locator("main").inner_text()[:1800]); print("CLIQUES", cliques)
