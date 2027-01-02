"""A pergunta sobre onde a pessoa mora, num navegador de verdade (205, UX-2600, UX-2602, SC-4700).

O que só o navegador mede: a lista que segue o estado, o campo de texto que fica quando ela não
vem, o município que some com "Prefiro não informar", o foco na recusa, o tamanho da página a
375 px, com e sem a pergunta, e a CSP.
"""

import pytest

from tests.fixtures.candidato import MODALIDADE_PPP

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from tests.fixtures.residencia import (  # noqa: E402
    SERRA,
    abrir,
    com_documentos,
    lugar,
    publicar_perguntando,
    responder,
)
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

LARGURAS = {"375": CELULAR, "1280": DESKTOP}


@pytest.fixture
def tela(navegador, live_server, settings, request, raiz_de_arquivos):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.fixture
def pronta(api_client, manager_headers, process_payload, raiz_de_arquivos, candidatos_registrados):
    """Tudo entregue, menos a resposta: o que sobra na página é a pergunta."""
    return com_documentos(abrir(publicar_perguntando(api_client, manager_headers, process_payload)))


def _abrir_a_inscricao(tela, inscricao, largura):
    pagina = tela.candidato(inscricao, viewport=LARGURAS[largura])
    pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{inscricao.id}/")
    # O script vem com `defer`: roda antes deste sinal (ver a jornada do Requerimento).
    pagina.wait_for_load_state("domcontentloaded")
    return pagina


def _sem_rolagem_horizontal(pagina):
    rolagem, visivel = pagina.evaluate(
        "[document.documentElement.scrollWidth, document.documentElement.clientWidth]"
    )
    assert rolagem <= visivel


@pytest.mark.parametrize("largura", list(LARGURAS))
def test_escolher_na_lista_ate_o_envio(tela, pronta, largura):
    pagina = _abrir_a_inscricao(tela, pronta, largura)
    estado = pagina.get_by_label("Em qual estado você reside?")
    municipio = pagina.get_by_label("Em qual município?")
    _sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "pergunta")

    expect(municipio).to_be_disabled()
    expect(municipio.locator("option")).to_have_text(["Escolha o estado primeiro"])

    estado.select_option("RJ")
    expect(municipio.locator("option", has_text="Niterói")).to_have_count(1)
    estado.select_option("ES")
    # Os 78 do estado e o convite a escolher.
    expect(municipio.locator("option")).to_have_count(79)
    expect(municipio).to_have_value("")
    municipio.select_option("Vila Velha")
    _sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "escolhido")
    pagina.get_by_role("button", name="Revisar inscrição").click()
    expect(pagina.get_by_text("Vila Velha/ES")).to_be_visible()
    tela.capturar(pagina, "revisao")
    pagina.locator("#veracidade").check()
    pagina.locator("#ciencia").check()
    pagina.get_by_role("button", name="Enviar inscrição").click()
    expect(pagina.get_by_role("heading", name="Sua inscrição foi enviada")).to_be_visible()
    pronta.refresh_from_db()
    assert lugar(pronta) == ("MUNICIPIO", "Vila Velha", "ES", "3205200")


@pytest.mark.parametrize("largura", list(LARGURAS))
def test_sem_a_lista_a_pessoa_digita_e_o_servidor_confere(tela, pronta, largura):
    """A lista fora do ar não impede a inscrição, e o que foi digitado sobrevive à recusa."""
    pagina = tela.candidato(pronta, viewport=LARGURAS[largura])
    pagina.route("**/municipios*.json", lambda rota: rota.abort())
    pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{pronta.id}/")
    pagina.get_by_label("Em qual estado você reside?").select_option("ES")
    municipio = pagina.locator("input#residencia-municipio")
    municipio.fill("Vila Vela")
    pagina.get_by_role("button", name="Revisar inscrição").click()

    recusa = pagina.get_by_text("Não encontramos esse município em Espírito Santo.")
    expect(recusa.first).to_be_visible()
    expect(pagina.locator("[data-recusa]")).to_be_focused()
    expect(municipio).to_have_value("Vila Vela")
    expect(municipio).to_have_attribute("aria-invalid", "true")
    tela.capturar(pagina, "recusa")

    municipio.fill("vila velha")
    pagina.get_by_role("button", name="Revisar inscrição").click()
    expect(pagina.get_by_text("Vila Velha/ES")).to_be_visible()


def test_a_pagina_ja_respondida_abre_com_o_municipio_na_lista(tela, pronta):
    responder(pronta, SERRA)
    pagina = _abrir_a_inscricao(tela, pronta, "375")
    municipio = pagina.locator("select#residencia-municipio")

    expect(municipio).to_have_value("Serra")
    expect(municipio.locator("option")).to_have_count(79)


def test_prefiro_nao_informar_esconde_o_municipio_e_basta(tela, pronta):
    pagina = _abrir_a_inscricao(tela, pronta, "375")
    pagina.get_by_label("Em qual estado você reside?").select_option("NAO_INFORMADA")
    expect(pagina.locator("#campo-do-municipio")).to_be_hidden()
    pagina.get_by_role("button", name="Revisar inscrição").click()

    expect(pagina.get_by_text("Prefere não informar")).to_be_visible()
    expect(pagina.get_by_role("button", name="Enviar inscrição")).to_be_visible()
    pronta.refresh_from_db()
    assert lugar(pronta) == ("NAO_INFORMADA", "", "", "")


@pytest.mark.parametrize("largura", list(LARGURAS))
def test_trocar_a_modalidade_no_meio_do_municipio(tela, pronta, largura):
    """A escolha se envia sozinha: a escolha vale, a lista muda e o estado escolhido fica."""
    pagina = _abrir_a_inscricao(tela, pronta, largura)
    pagina.get_by_label("Em qual estado você reside?").select_option("ES")
    pagina.locator(f'[name=modalidade][value="{MODALIDADE_PPP}"]').check()

    # Na tela, e não só na página: esta resposta não redireciona, e voltava ao alto.
    expect(pagina.get_by_text("A lista de documentos mudou.")).to_be_in_viewport()
    expect(pagina.locator(f'[name=modalidade][value="{MODALIDADE_PPP}"]')).to_be_checked()
    expect(pagina.get_by_label("Em qual estado você reside?")).to_have_value("ES")
    expect(pagina.get_by_label("Em qual município?").locator("option")).to_have_count(79)
    expect(pagina.get_by_text("2 de 3 obrigatórios anexados")).to_be_visible()
    tela.capturar(pagina, "modalidade-guardada")
    pronta.refresh_from_db()
    assert str(pronta.modality_id) == MODALIDADE_PPP


def test_a_pergunta_cabe_em_quatrocentos_pixels(tela, pronta):
    """SC-4706, medido na mesma página: a altura dela com e sem o bloco da pergunta."""
    pagina = _abrir_a_inscricao(tela, pronta, "375")
    com, sem = pagina.evaluate(
        """() => {
          const altura = () => document.documentElement.scrollHeight;
          const com = altura();
          document.getElementById('onde-mora').remove();
          return [com, altura()];
        }"""
    )

    assert 0 < com - sem <= 400, com - sem


def test_onde_mora_se_guarda_ao_sair_e_nao_desfaz_o_telefone_de_outra_aba(tela, pronta):
    """O município vira seletor por `municipio.js`, e ainda assim os dois vão juntos (275)."""
    largura = next(iter(LARGURAS))
    antiga = _abrir_a_inscricao(tela, pronta, largura)
    outra = _abrir_a_inscricao(tela, pronta, largura)
    outra.locator("#telefone").fill("(27) 98888-1111")
    outra.locator("#telefone").blur()
    expect(outra.locator(".campo:has(#telefone) .estado-do-campo")).to_have_text("✓ Salvo")

    antiga.get_by_label("Em qual estado você reside?").select_option("ES")
    expect(antiga.locator("#onde-mora .estado-do-campo")).to_contain_text(
        "Falta o município. Ainda não salvo."
    )
    antiga.get_by_label("Em qual município?").select_option("Vila Velha")
    expect(antiga.locator("#onde-mora .estado-do-campo")).to_have_text("✓ Salvo")
    pronta.refresh_from_db()
    assert {"ES", "Vila Velha"} <= set(lugar(pronta))
    assert pronta.telefone == "(27) 98888-1111"
