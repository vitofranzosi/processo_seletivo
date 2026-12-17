"""O comunicado do Edital num navegador de verdade (192, SC-3200, SC-3209, T052).

O que só o navegador mede, e o cliente de teste não vê:

- **a página única** (UX-1206): escrever, guardar e ver a prévia, e o botão de publicar que
  desabilita quando o texto muda depois da prévia (sem o script, é o servidor que recusa);
- **a jornada inteira dos cenários 1 e 2 do quickstart**: publicar o nº 1, ler na página pública,
  torná-lo sem efeito com um substituto, e ver o nº 1 marcado e o nº 2 no topo;
- **o celular**: a página pública do comunicado a 375 px, sem rolagem horizontal;
- **a CSP**: nenhuma violação, que no servidor não deixa rastro.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.comunicados.models import Comunicado  # noqa: E402
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE  # noqa: E402
from tests.fixtures.publicacao import publish_original  # noqa: E402
from tests.interface.conftest import identificar  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

OUVIR_A_CSP = """
window.__violacoes = [];
document.addEventListener('securitypolicyviolation', (e) => {
  window.__violacoes.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline'));
});
"""

TEXTO = (
    "A aula inaugural será no dia 03/09/2026, às 19h, pelo canal do Cefor:\n"
    "https://www.youtube.com/@cefor\n\n"
    "• Quem tem matrícula homologada recebe o acesso ao AVA até 02/09.\n"
    "• Dúvidas: coordenacao@cefor.ifes.edu.br"
)


@pytest.fixture
def publicado(settings, api_client, manager_headers, process_payload):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    return publish_original(api_client, manager_headers, process_payload)


def _sessao(live_server):
    cliente = Client()
    identificar(cliente, "carla.publicadora", ["elaborador", "publicador"])
    return {
        "name": "sessionid",
        "value": cliente.cookies["sessionid"].value,
        "url": live_server.url,
    }


def _pagina(navegador, live_server, largura=1280, altura=900, *, com_sessao=True):
    contexto = navegador.new_context(viewport={"width": largura, "height": altura}, locale="pt-BR")
    if com_sessao:
        contexto.add_cookies([_sessao(live_server)])
    contexto.add_init_script(OUVIR_A_CSP)
    return contexto.new_page()


def _publicar_pela_pagina(pagina, *, titulo=None, texto=None):
    """Guardar e ver a prévia, declarar e publicar — na página do rascunho, sem sair dela."""
    if titulo is not None:
        pagina.get_by_label("Título").fill(titulo)
    if texto is not None:
        pagina.locator("#texto").fill(texto)
    pagina.locator("#autoridade").select_option(str(AUTORIDADE_DA_SUITE))
    pagina.get_by_role("button", name="Guardar e ver a prévia").click()
    # A prévia de antes continua na página até a nova chegar, com o botão que o script desabilitou:
    # é o botão habilitado que diz que a página nova chegou.
    expect(pagina.get_by_role("button", name="Publicar o comunicado")).to_be_enabled()
    pagina.locator("#declaracao").check()
    pagina.get_by_role("button", name="Publicar o comunicado").click()


def test_publicar_ler_e_tornar_sem_efeito(navegador, live_server, publicado):
    gestao = _pagina(navegador, live_server)
    gestao.goto(live_server.url + reverse("interface:detalhe", args=[publicado.id]))

    # Cenário 1: escrever, conferir e publicar numa página só.
    gestao.get_by_role("button", name="Novo comunicado").click()
    expect(gestao.get_by_text("Um comunicado não interrompe as inscrições.")).to_be_visible()
    gestao.get_by_label("Título").fill("Aula inaugural")
    gestao.locator("#texto").fill(TEXTO)
    gestao.locator("#autoridade").select_option(str(AUTORIDADE_DA_SUITE))
    gestao.get_by_role("button", name="Guardar e ver a prévia").click()
    expect(gestao.get_by_text("Comunicado nº 1 — Edital")).to_be_visible()
    publicar = gestao.get_by_role("button", name="Publicar o comunicado")
    expect(publicar).to_be_enabled()
    # Mudou o texto depois da prévia: o botão espera a prévia nova.
    gestao.locator("#texto").fill(TEXTO + "\n\nUma frase a mais.")
    expect(publicar).to_be_disabled()
    expect(gestao.get_by_text("O texto mudou depois da prévia")).to_be_visible()
    _publicar_pela_pagina(gestao)
    expect(gestao.get_by_text("Comunicado nº 1 publicado.")).to_be_visible()
    assert gestao.evaluate("window.__violacoes") == []

    # O candidato lê no celular, sem sessão.
    celular = _pagina(navegador, live_server, 375, 812, com_sessao=False)
    celular.goto(live_server.url + reverse("portal:selecao", args=[publicado.id]))
    celular.get_by_role("link", name="Comunicado nº 1 — Aula inaugural").click()
    expect(celular.get_by_role("heading", name="Comunicado nº 1 — Aula inaugural")).to_be_visible()
    expect(celular.get_by_role("link", name="https://www.youtube.com/@cefor")).to_have_attribute(
        "rel", "noopener noreferrer"
    )
    largura = celular.evaluate(
        "[document.documentElement.scrollWidth, document.documentElement.clientWidth]"
    )
    assert largura[0] <= largura[1], largura
    assert celular.evaluate("window.__violacoes") == []

    # Cenário 2: tornar sem efeito com um substituto.
    gestao.goto(live_server.url + reverse("interface:comunicado", args=[publicado.id, 1]))
    gestao.get_by_role("link", name="Tornar sem efeito").click()
    gestao.locator("#motivo").fill("O texto citava a hora errada da aula inaugural.")
    gestao.get_by_label("Publicar um comunicado novo no lugar").check()
    gestao.get_by_role("button", name="Continuar").click()
    expect(
        gestao.get_by_text("O nº 1 só fica sem efeito quando este for publicado")
    ).to_be_visible()
    _publicar_pela_pagina(gestao, texto=TEXTO.replace("19h", "20h"))
    expect(gestao.get_by_text("Comunicado nº 2 publicado.")).to_be_visible()

    celular.goto(live_server.url + reverse("portal:selecao", args=[publicado.id]))
    lista = celular.locator(".documentos-do-edital").inner_text()
    assert lista.index("Comunicado nº 2") < lista.index("Comunicado nº 1")
    assert "Sem efeito desde" in lista
    assert Comunicado.objects.filter(edital=publicado).count() == 2
    assert gestao.evaluate("window.__violacoes") == []
