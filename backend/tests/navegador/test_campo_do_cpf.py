"""A máscara do CPF num navegador de verdade: "Seus dados" e a confirmação de participação anterior.

O que o servidor promete ao script está em `tests/integration/identidade/test_campo_do_cpf.py`.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.identidade.application import associacao  # noqa: E402
from processo_seletivo.identidade.models import DesafioDeAcesso  # noqa: E402
from tests.contract.portal.test_reconciliacao import ate_o_convite, legada  # noqa: E402, F401

pytestmark = pytest.mark.django_db(transaction=True)

ONZE = "Informe um CPF com 11 dígitos."
INVALIDO = "Estes números não formam um CPF válido. Confira o que digitou."
OUVIR_A_CSP = """
window.__violacoes = [];
document.addEventListener('securitypolicyviolation', (e) => {
  window.__violacoes.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline'));
});
"""


@pytest.fixture
def abrir(navegador, live_server):
    contextos = []

    def _abrir(cliente, rota):
        contexto = navegador.new_context(viewport={"width": 375, "height": 740})
        contextos.append(contexto)
        contexto.add_cookies(
            [
                {
                    "name": "sessionid",
                    "value": cliente.cookies["sessionid"].value,
                    "url": live_server.url,
                }
            ]
        )
        contexto.add_init_script(OUVIR_A_CSP)
        pagina = contexto.new_page()
        pagina.set_default_timeout(10_000)
        pagina.goto(live_server.url + reverse(rota))
        return pagina

    yield _abrir
    for contexto in contextos:
        assert contexto.pages[0].evaluate("window.__violacoes") == []
        contexto.close()


@pytest.fixture
def pagina(abrir):
    identidade = associacao.criar_identidade_com("cpf@exemplo.test", "cpf@exemplo.test")
    cliente = Client()
    sessao = cliente.session
    sessao["portal_identidade"] = str(identidade.pk)
    sessao.save()
    return abrir(cliente, "portal:meus-dados")


def _campo(pagina):
    return pagina.locator("#cpf")


def _cursor(pagina, posicao):
    _campo(pagina).evaluate("(campo, p) => campo.setSelectionRange(p, p)", posicao)


def test_so_numeros_ganham_os_pontos_e_o_traco(pagina):
    _campo(pagina).press_sequentially("12345678909")

    expect(_campo(pagina)).to_have_value("123.456.789-09")


@pytest.mark.parametrize("colado", ["123.456.789-09", " 123 456 789 09 ", "CPF 12345678909"])
def test_o_valor_colado_fica_na_mesma_forma(pagina, colado):
    _campo(pagina).fill(colado)

    expect(_campo(pagina)).to_have_value("123.456.789-09")


def test_apagar_funciona_ate_o_fim(pagina):
    _campo(pagina).press_sequentially("12345678909")
    for _ in range(14):
        _campo(pagina).press("Backspace")

    expect(_campo(pagina)).to_have_value("")


def test_delete_atravessa_a_pontuacao(pagina):
    _campo(pagina).press_sequentially("12345678909")
    _cursor(pagina, 3)
    _campo(pagina).press("Delete")
    expect(_campo(pagina)).to_have_value("123.456.789-09")
    _campo(pagina).press("Delete")

    expect(_campo(pagina)).to_have_value("123.567.890-9")


def test_corrigir_no_meio_nao_perde_digito_nem_joga_o_cursor_para_o_fim(pagina):
    """Acrescentar antes de apagar: o dígito a mais aparece, e o último não se perde."""
    _campo(pagina).press_sequentially("12395678909")
    _cursor(pagina, 5)  # depois do 9 errado
    _campo(pagina).press_sequentially("4")
    expect(_campo(pagina)).to_have_value("123.945.678-909")
    _cursor(pagina, 5)
    _campo(pagina).press("Backspace")

    expect(_campo(pagina)).to_have_value("123.456.789-09")
    assert _campo(pagina).evaluate("campo => campo.selectionStart") == 3


@pytest.mark.parametrize(
    ("digitado", "frase"), [("123", ONZE), ("123456789091", ONZE), ("12345678900", INVALIDO)]
)
def test_a_recusa_aparece_ao_sair_e_some_ao_corrigir(pagina, digitado, frase):
    _campo(pagina).press_sequentially(digitado)
    expect(pagina.locator("#erro-cpf")).to_have_count(0)
    _campo(pagina).press("Tab")

    expect(pagina.locator("#erro-cpf")).to_have_text(frase)
    expect(_campo(pagina)).to_have_attribute("aria-invalid", "true")
    expect(_campo(pagina)).to_have_attribute("aria-describedby", "erro-cpf")

    _campo(pagina).fill("12345678909")
    _campo(pagina).press("Tab")
    expect(pagina.locator("#erro-cpf")).to_have_count(0)
    assert _campo(pagina).get_attribute("aria-invalid") is None


def test_sair_do_campo_vazio_nao_recusa(pagina):
    _campo(pagina).focus()
    _campo(pagina).press("Tab")

    expect(pagina.locator("#erro-cpf")).to_have_count(0)


def test_em_seus_dados_o_servidor_responde_os_tres_campos_de_uma_vez(pagina):
    _campo(pagina).press_sequentially("123")
    pagina.get_by_role("button", name="Continuar").click()

    expect(pagina.locator("#erro-nome")).to_be_visible()
    expect(pagina.locator("#erro-cpf")).to_have_text(ONZE)
    expect(pagina.locator("#erro-data_nascimento")).to_be_visible()


def test_o_clique_no_rotulo_da_data_nao_se_perde(pagina):
    """A recusa empurra o que está abaixo: entre apertar e soltar, o rótulo sairia do lugar."""
    _campo(pagina).press_sequentially("123")
    alvo = pagina.locator("label[for=data_nascimento]")
    # O campo do nome social (243) o empurrou para baixo da janela do celular.
    alvo.scroll_into_view_if_needed()
    rotulo = alvo.bounding_box()
    pagina.mouse.move(rotulo["x"] + 20, rotulo["y"] + 5)
    pagina.mouse.down()
    pagina.mouse.up()

    expect(pagina.locator("#data_nascimento")).to_be_focused()


def test_trocar_de_aba_no_meio_da_digitacao_nao_recusa(pagina):
    """O blur da janela chega ao campo, mas a pessoa não saiu dele: foi conferir o número."""
    _campo(pagina).press_sequentially("123")
    _campo(pagina).evaluate("campo => campo.dispatchEvent(new FocusEvent('blur'))")

    expect(pagina.locator("#erro-cpf")).to_have_count(0)


# --- A confirmação de participação anterior --------------------------------------------------


@pytest.fixture
def convite(abrir, legada):  # noqa: F811
    cliente = Client()
    ate_o_convite(cliente)
    return abrir(cliente, "portal:acesso-reconciliar")


def test_cpf_malformado_nao_gasta_tentativa(convite):
    _campo(convite).press_sequentially("123")
    convite.get_by_role("button", name="Confirmar agora").click()

    expect(convite.locator("#erro-cpf")).to_have_text(ONZE)
    expect(_campo(convite)).to_be_focused()
    assert DesafioDeAcesso.objects.get().tentativas_cpf == 0


def test_continuar_sem_isso_funciona_com_o_cpf_pela_metade(convite):
    """Um clique só: a recusa ao sair do campo não pode empurrar o botão de baixo do dedo."""
    _campo(convite).press_sequentially("123")
    botao = convite.get_by_role("button", name="Continuar sem isso").bounding_box()
    convite.mouse.move(botao["x"] + 20, botao["y"] + 5)
    convite.mouse.down()
    convite.mouse.up()

    convite.wait_for_url(lambda url: "reconciliar" not in url)


def test_o_cpf_certo_confirma(convite):
    _campo(convite).press_sequentially("12345678909")
    convite.get_by_role("button", name="Confirmar agora").click()

    convite.wait_for_url("**" + reverse("portal:inscricoes"))
