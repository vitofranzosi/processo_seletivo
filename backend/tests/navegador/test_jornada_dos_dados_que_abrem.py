"""Do clique na vaga à inscrição aberta, num navegador de verdade (269, UX-5800 a UX-5802).

`NAVEGADOR_CAPTURAS=<pasta>` grava os passos.
"""

import re

import pytest
from django.core import mail

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from tests.fixtures.candidato import PERFIL_DOCENTE  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.mark.parametrize("viewport", [CELULAR, DESKTOP], ids=["375", "1280"])
def test_um_toque_depois_dos_dados(tela, selecao, viewport):
    pagina = tela._nova(viewport)
    pagina.goto(f"{tela.servidor.url}/selecoes/{selecao.id}/")
    pagina.locator(f'form[action$="/vagas/{PERFIL_DOCENTE}/inscrever"] button').click()
    mail.outbox.clear()
    pagina.get_by_label("Seu e-mail").fill("nova@exemplo.test")
    pagina.get_by_role("button", name="Receber código de acesso").click()
    pagina.wait_for_url("**/acesso/codigo")
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    pagina.get_by_label("Código de seis dígitos").fill(codigo)
    pagina.get_by_role("button", name="Confirmar código e continuar a inscrição").click()

    botao = pagina.get_by_role("button", name="Salvar dados e continuar a inscrição")
    expect(botao).to_be_visible()
    expect(botao).to_have_accessible_description(re.compile("Ela ainda não será enviada"))
    pagina.get_by_label("Nome civil completo").fill("Pessoa de Teste")
    pagina.get_by_label("CPF").fill("123.456.789-09")
    pagina.get_by_label("Data de nascimento").fill("01/01/2000")
    botao.scroll_into_view_if_needed()
    # A vaga e a consequência estão na mesma tela que o botão, e não só no alto da página.
    expect(pagina.locator("#o-que-abre")).to_be_in_viewport()
    assert pagina.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )
    tela.capturar(pagina, "seus-dados")
    assert not Inscricao.objects.exists()

    botao.click()

    expect(pagina.get_by_role("heading", name="Sua inscrição", level=1)).to_be_visible()
    expect(
        pagina.get_by_text("Seus dados foram salvos, e a sua inscrição está aberta.")
    ).to_be_visible()
    expect(pagina.get_by_text("A inscrição ainda não foi enviada.")).to_be_visible()
    tela.capturar(pagina, "inscricao-aberta")
    assert Inscricao.objects.count() == 1
