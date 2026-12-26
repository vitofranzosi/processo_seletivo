"""A renúncia à vaga num navegador de verdade, da pessoa à comissão (208, SC-5007, UX-2903).

O que só o navegador mede, e o cliente de teste não vê:

- **o caminho inteiro**: a pessoa lê, pede o código, confirma e baixa o comprovante; a comissão
  registra; e a vaga aparece livre sem ninguém convocado;
- **o teclado**: as três telas da pessoa se percorrem com Tab, Espaço e Enter, e a recusa recebe o
  foco;
- **sem script**, porque a renúncia não pode depender dele;
- **o celular**: a 375 px, sem rolagem horizontal, no portal e na gestão;
- **a CSP**: nenhuma violação, que no servidor não deixa rastro.

`NAVEGADOR_CAPTURAS=<pasta>` grava cada tela, como nas jornadas de acesso.
"""

import os
import re
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.core import mail  # noqa: E402
from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.convocacao.domain import nomes  # noqa: E402
from processo_seletivo.convocacao.models import (  # noqa: E402
    Convocacao,
    DesfechoDaConvocacao,
    RenunciaAVaga,
)
from tests.fixtures.atendimento import endereco_da_pessoa  # noqa: E402
from tests.fixtures.candidato import identificar as identificar_candidato  # noqa: E402
from tests.fixtures.duas_listas import montar_duas_listas  # noqa: E402
from tests.fixtures.renuncia import identidade_de, renuncia_de  # noqa: E402
from tests.fixtures.sorteio import LISTA_PPI, MARCO  # noqa: E402
from tests.interface.conftest import identificar as identificar_na_gestao  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

CODIGO_NO_EMAIL = re.compile(r"^\s{4}(\d+)\s*$", re.MULTILINE)
OUVIR_A_CSP = """
window.__violacoes = [];
document.addEventListener('securitypolicyviolation', (e) => {
  window.__violacoes.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline'));
});
"""


@pytest.fixture
def cenario(settings, gestor, api_client, manager_headers, process_payload):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    montado.publicar(*montado.chamar_nas_duas())
    return montado


def _pagina(navegador, live_server, entrar, *, largura=1280, altura=900, script=True):
    contexto = navegador.new_context(
        viewport={"width": largura, "height": altura},
        locale="pt-BR",
        java_script_enabled=script,
        accept_downloads=True,
    )
    cliente = Client()
    entrar(cliente)
    contexto.add_cookies(
        [
            {
                "name": "sessionid",
                "value": cliente.cookies["sessionid"].value,
                "url": live_server.url,
            }
        ]
    )
    if script:
        contexto.add_init_script(OUVIR_A_CSP)
    pagina = contexto.new_page()
    pagina.set_default_timeout(10_000)
    return pagina


def _da_pessoa(navegador, live_server, cenario, **opcoes):
    return _pagina(
        navegador,
        live_server,
        lambda cliente: identificar_candidato(cliente, identidade_de(cenario.pessoa)),
        **opcoes,
    )


def _da_comissao(navegador, live_server, **opcoes):
    return _pagina(
        navegador,
        live_server,
        lambda cliente: identificar_na_gestao(cliente, "carlos", ["gestor"]),
        **opcoes,
    )


def _capturar(pagina, rotulo):
    pasta = os.getenv("NAVEGADOR_CAPTURAS")
    if pasta:
        destino = Path(pasta) / f"208-{rotulo}.png"
        destino.parent.mkdir(parents=True, exist_ok=True)
        pagina.screenshot(path=str(destino), full_page=True)


def _cabe_na_largura(pagina):
    rolagem, visivel = pagina.evaluate(
        "[document.documentElement.scrollWidth, document.documentElement.clientWidth]"
    )
    assert rolagem <= visivel, (rolagem, visivel)


def _endereco(live_server, nome, cenario):
    return live_server.url + reverse(f"portal:{nome}", args=[cenario.pessoa])


def _na_ppi(cenario):
    """A convocação cuja página tem os atos da comissão (216)."""
    return Convocacao.objects.get(inscricao_id=cenario.pessoa, lista_id=LISTA_PPI)


def _abrir_a_oferta(pagina):
    """O bloco vem recolhido (UX-2900): a ação só existe para quem o abre."""
    expect(pagina.get_by_role("link", name="Desistir desta vaga")).to_be_hidden()
    pagina.get_by_text("Não vou ocupar esta vaga").click()


def _codigo():
    return CODIGO_NO_EMAIL.search(mail.outbox[-1].body).group(1)


def _tabular_ate(pagina, alvo, limite=60):
    """Percorre com Tab até o elemento: se ele não entra na ordem do teclado, o caso falha."""
    for _ in range(limite):
        if alvo.evaluate("e => e === document.activeElement"):
            return
        pagina.keyboard.press("Tab")
    raise AssertionError(f"o teclado não chega a {alvo}")


def test_da_pessoa_a_comissao(navegador, live_server, cenario):
    pessoa = _da_pessoa(navegador, live_server, cenario)
    pessoa.goto(_endereco(live_server, "convocacao", cenario))
    _capturar(pessoa, "01-convocacao")
    _abrir_a_oferta(pessoa)
    pessoa.get_by_role("link", name="Desistir desta vaga").click()
    expect(pessoa.get_by_text("Nada foi registrado ainda.")).to_be_visible()
    _capturar(pessoa, "02-consequencias")
    pessoa.get_by_role("button", name="Continuar e receber o código").click()
    expect(pessoa.get_by_role("heading", name="Confirme a sua renúncia")).to_be_visible()
    _capturar(pessoa, "03-confirmar")

    pessoa.get_by_label("Código recebido por e-mail").fill("000000")
    pessoa.get_by_role("checkbox").check()
    pessoa.get_by_role("button", name="Confirmar minha renúncia à vaga").click()
    recusa = pessoa.get_by_role("alert")
    expect(recusa).to_contain_text("Nada foi registrado.")
    expect(recusa).to_be_focused()
    _capturar(pessoa, "04-codigo-errado")
    assert not RenunciaAVaga.objects.exists()

    pessoa.get_by_label("Código recebido por e-mail").fill(_codigo())
    pessoa.get_by_role("checkbox").check()
    pessoa.get_by_role("button", name="Confirmar minha renúncia à vaga").click()
    expect(pessoa.get_by_role("heading", name="Você renunciou a esta vaga")).to_be_visible()
    expect(pessoa.get_by_text("Enviamos um recibo para os e-mails da sua conta.")).to_be_visible()
    _capturar(pessoa, "05-renuncia-confirmada")
    ato = RenunciaAVaga.objects.get()
    with pessoa.expect_download() as baixado:
        pessoa.get_by_role("link", name="Baixar o comprovante").click()
    assert ato.protocolo in baixado.value.suggested_filename
    for nome, rotulo in (
        ("convocacao", "06-convocacao-depois"),
        ("acompanhamento", "07-acompanhamento"),
    ):
        pessoa.goto(_endereco(live_server, nome, cenario))
        _capturar(pessoa, rotulo)
    pessoa.goto(live_server.url + reverse("portal:inscricoes"))
    expect(pessoa.get_by_text("Renúncia à vaga confirmada").first).to_be_visible()
    _capturar(pessoa, "08-minhas-inscricoes")

    comissao = _da_comissao(navegador, live_server)
    convocacoes = Convocacao.objects.count()
    comissao.goto(live_server.url + endereco_da_pessoa(_na_ppi(cenario)))
    expect(comissao.get_by_text("Renúncia à espera de registro").first).to_be_visible()
    _capturar(comissao, "09-gestao-cartao")
    comissao.get_by_role("button", name="Registrar a renúncia").click()
    expect(comissao.get_by_text("Ninguém é convocado por este registro.")).to_be_visible()
    _capturar(comissao, "10-gestao-conferencia")
    comissao.locator("#conferir-o-texto").get_by_role("button", name="Registrar a renúncia").click()
    expect(comissao.get_by_text(f"Renúncia {ato.protocolo} registrada.")).to_be_visible()
    _capturar(comissao, "11-gestao-registrada")
    assert DesfechoDaConvocacao.objects.filter(renuncia=ato).count() == 2
    assert Convocacao.objects.count() == convocacoes
    historico = reverse("interface:convocacao-historico", args=[cenario.edital.id, MARCO])
    comissao.goto(f"{live_server.url}{historico}?lista={LISTA_PPI}")
    _capturar(comissao, "12-gestao-historico")

    pessoa.goto(_endereco(live_server, "renuncia", cenario))
    expect(pessoa.get_by_role("heading", name="Renúncia registrada")).to_be_visible()
    _capturar(pessoa, "13-renuncia-registrada")
    for pagina in (pessoa, comissao):
        assert pagina.evaluate("window.__violacoes") == []


def test_so_com_o_teclado(navegador, live_server, cenario):
    pessoa = _da_pessoa(navegador, live_server, cenario)
    pessoa.goto(_endereco(live_server, "convocacao", cenario))
    _tabular_ate(pessoa, pessoa.get_by_text("Não vou ocupar esta vaga"))
    pessoa.keyboard.press("Enter")
    _tabular_ate(pessoa, pessoa.get_by_role("link", name="Desistir desta vaga"))
    pessoa.keyboard.press("Enter")
    pessoa.wait_for_url("**/renunciar")
    _tabular_ate(pessoa, pessoa.get_by_role("button", name="Continuar e receber o código"))
    pessoa.keyboard.press("Enter")
    pessoa.wait_for_url("**/renunciar/confirmar")
    _tabular_ate(pessoa, pessoa.get_by_label("Código recebido por e-mail"))
    pessoa.keyboard.type(_codigo())
    _tabular_ate(pessoa, pessoa.get_by_role("checkbox"))
    pessoa.keyboard.press("Space")
    _tabular_ate(pessoa, pessoa.get_by_role("button", name="Confirmar minha renúncia à vaga"))
    pessoa.keyboard.press("Enter")

    expect(pessoa.get_by_role("heading", name="Você renunciou a esta vaga")).to_be_visible()
    assert RenunciaAVaga.objects.count() == 1


def test_sem_script_e_no_celular(navegador, live_server, cenario):
    pessoa = _da_pessoa(navegador, live_server, cenario, largura=375, altura=812, script=False)
    pessoa.goto(_endereco(live_server, "convocacao", cenario))
    _abrir_a_oferta(pessoa)
    pessoa.get_by_role("link", name="Desistir desta vaga").click()
    pessoa.get_by_role("button", name="Continuar e receber o código").click()
    pessoa.get_by_label("Código recebido por e-mail").fill(_codigo())
    pessoa.get_by_role("checkbox").check()
    pessoa.get_by_role("button", name="Confirmar minha renúncia à vaga").click()

    expect(pessoa.get_by_role("heading", name="Você renunciou a esta vaga")).to_be_visible()


def test_a_375_pixels_nada_rola_para_o_lado(navegador, live_server, cenario):
    pessoa = _da_pessoa(navegador, live_server, cenario, largura=375, altura=812)
    pessoa.goto(_endereco(live_server, "convocacao", cenario))
    _cabe_na_largura(pessoa)
    _capturar(pessoa, "20-celular-convocacao")
    _abrir_a_oferta(pessoa)
    pessoa.get_by_role("link", name="Desistir desta vaga").click()
    _cabe_na_largura(pessoa)
    _capturar(pessoa, "21-celular-consequencias")
    pessoa.get_by_role("button", name="Continuar e receber o código").click()
    _cabe_na_largura(pessoa)
    _capturar(pessoa, "22-celular-confirmar")
    renuncia_de(cenario.pessoa)
    pessoa.goto(_endereco(live_server, "renuncia", cenario))
    _cabe_na_largura(pessoa)
    _anuncia_o_que_e(pessoa)
    _capturar(pessoa, "23-celular-renuncia")
    pessoa.goto(_endereco(live_server, "convocacao", cenario))
    _cabe_na_largura(pessoa)
    _anuncia_o_que_e(pessoa)
    _capturar(pessoa, "26-celular-convocacao-depois")

    comissao = _da_comissao(navegador, live_server, largura=375, altura=812)
    comissao.goto(live_server.url + endereco_da_pessoa(_na_ppi(cenario)))
    _cabe_na_largura(comissao)
    comissao.get_by_text("Tornar a renúncia sem efeito", exact=True).click()
    _cabe_na_largura(comissao)
    _capturar(comissao, "24-celular-gestao-cartao")
    comissao.get_by_role("button", name="Registrar a renúncia").click()
    expect(comissao.locator("#conferir-o-texto")).to_be_visible()
    _cabe_na_largura(comissao)
    _capturar(comissao, "25-celular-gestao-conferencia")


SEM_NOME = """
() => [...document.querySelectorAll('main a[href], main button, main input:not([type=hidden])')]
  .filter((e) => {
    const rotulos = [...(e.labels || [])].map((r) => r.textContent.trim()).join('');
    return !(e.textContent.trim() || e.getAttribute('aria-label') || rotulos);
  })
  .map((e) => e.outerHTML)
"""
TITULOS = "() => [...document.querySelectorAll('h1,h2,h3,h4')].map((t) => Number(t.tagName[1]))"


def _anuncia_o_que_e(pagina):
    """O que o leitor de tela usa para andar: um `h1`, níveis sem salto, e controle com nome."""
    titulos = pagina.evaluate(TITULOS)
    assert titulos.count(1) == 1, titulos
    assert all(b - a <= 1 for a, b in zip(titulos, titulos[1:], strict=False)), titulos
    assert pagina.evaluate(SEM_NOME) == []


@pytest.mark.parametrize(("largura", "altura"), [(1280, 900), (320, 640)])
def test_quem_ja_aceitou_le_que_deixa_a_vaga_aceita(
    navegador, live_server, cenario, largura, altura
):
    """A US6, e a 320 px: é a largura de quem amplia a tela a 400% (SC-5007)."""
    aceita = Convocacao.objects.get(inscricao_id=cenario.pessoa, lista_id=LISTA_PPI)
    cenario.desfechar(aceita.id, nomes.ACEITE, chave="208-aceite")
    pessoa = _da_pessoa(navegador, live_server, cenario, largura=largura, altura=altura)

    def conferir(rotulo):
        _cabe_na_largura(pessoa)
        _anuncia_o_que_e(pessoa)
        _capturar(pessoa, f"3{rotulo}-aceite-{largura}")

    pessoa.goto(_endereco(live_server, "convocacao", cenario))
    conferir("0-convocacao")
    _abrir_a_oferta(pessoa)
    expect(pessoa.get_by_text("ainda pode desistir dela")).to_be_visible()
    # Com a vaga aceita, não há documento nem prazo em que ajudar (UX-2900).
    expect(pessoa.get_by_text("Precisa de ajuda com os documentos")).to_have_count(0)
    pessoa.get_by_role("link", name="Desistir desta vaga").click()
    expect(pessoa.get_by_text("Quer continuar com a vaga já aceita")).to_be_visible()
    conferir("1-consequencias")
    pessoa.get_by_role("button", name="Continuar e receber o código").click()
    pessoa.get_by_label("Código recebido por e-mail").fill(_codigo())
    pessoa.get_by_role("checkbox").check()
    conferir("2-confirmar")
    pessoa.get_by_role("button", name="Confirmar minha renúncia à vaga").click()
    expect(pessoa.get_by_role("heading", name="Você renunciou a esta vaga")).to_be_visible()
    conferir("3-renuncia")

    comissao = _da_comissao(navegador, live_server, largura=max(largura, 375), altura=altura)
    comissao.goto(live_server.url + endereco_da_pessoa(_na_ppi(cenario)))
    # O pacote já não a leva (FR-11236): dizer "apta" aqui contradiria a tela da formalização.
    expect(comissao.get_by_text("Apto para formalização")).to_have_count(0)
    comissao.get_by_role("button", name="Registrar a renúncia").click()
    expect(comissao.locator("#conferir-o-texto")).to_be_visible()
    _cabe_na_largura(comissao)
    _capturar(comissao, f"34-aceite-gestao-{largura}")
