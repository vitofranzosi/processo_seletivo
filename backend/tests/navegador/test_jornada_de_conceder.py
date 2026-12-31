"""Quem, onde e o quê, sem sair da página (260, SC-9400, SC-9401).

O que só o navegador mostra: a busca enquanto se digita, os papéis que voltam do servidor a cada
troca, o voltar do navegador, a CSP e a largura do celular.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.utils import timezone  # noqa: E402

from processo_seletivo.processos.models import Edital, ProcessoSeletivo  # noqa: E402
from processo_seletivo.seguranca import acessos as catalogo  # noqa: E402
from processo_seletivo.seguranca.models import RevogacaoDeVinculo, Vinculo  # noqa: E402
from tests.navegador.test_jornada_da_pagina_do_processo import (  # noqa: E402
    OUVIR_A_CSP,
    rola_de_lado,
)
from tests.seguranca.apoio import AGORA, pessoa, vincular  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
BIA = {"nome": "Bia Reis", "email": "bia.reis@exemplo.test"}


@pytest.fixture
def processo():
    agora = timezone.now()
    novo = ProcessoSeletivo.objects.create(
        institution_scope="cefor",
        institutional_code="PS-2027-061",
        title="Tutores a distância",
        created_at=agora,
        created_by="fixture",
        last_changed_at=agora,
    )
    Edital.objects.create(
        processo=novo,
        institution_scope="cefor",
        number="61",
        year=2027,
        title="Tutores a distância",
        status="EM_ELABORACAO",
        created_at=agora,
        created_by="fixture",
    )
    return novo


@pytest.mark.parametrize("largura", [1280, 375])
def test_do_processo_recem_criado_ao_papel_concedido(jornada, processo, largura):
    bia = pessoa("bia", **BIA)
    vincular(bia, "cefor", "gestor")
    vincular(bia, "cefor", catalogo.ADMINISTRADOR_DE_ACESSOS)
    ana = pessoa("ana", nome="Ana Paula da Silva", email="ana.silva@exemplo.test")
    pessoa("outra", nome="Ana Paula de Souza", email="ana.souza@exemplo.test")
    vincular(ana, "cefor", "publicador")
    pagina = jornada.pessoa()
    pagina.set_viewport_size({"width": largura, "height": 800})
    pagina.context.add_init_script(OUVIR_A_CSP)
    jornada.entrar(pagina, "bia", **BIA)
    pagina.goto(f"{jornada.servidor.url}/gestao/processos/{processo.pk}/")

    # O Processo diz o que falta agora e leva direto à concessão nele.
    expect(pagina.get_by_text("Falta definir quem vai elaborar o Edital")).to_be_visible()
    assert not rola_de_lado(pagina)
    pagina.get_by_role("link", name="Conceder acesso neste Processo").click()
    expect(pagina.locator(".onde-vale")).to_contain_text("PS-2027-061")

    # A busca enquanto se digita, com o e-mail a separar as homônimas.
    pagina.get_by_label("Nome ou e-mail da pessoa").press_sequentially("ana paula", delay=20)
    expect(pagina.locator(".escolhas li")).to_have_count(2)
    pagina.locator(".escolhas a", has_text="ana.silva@exemplo.test").click()
    expect(pagina.get_by_role("heading", name="O que pode fazer?")).to_be_focused()
    expect(pagina.get_by_label("Publicador")).to_be_disabled()
    pagina.get_by_label("Elaborador").check()

    # Trocar o lugar relê os papéis: a marca de agora não atravessa, e o Publicador vem marcado.
    pagina.get_by_role("link", name="Mudar onde vale").click()
    pagina.get_by_role("link", name="Em toda a unidade").click()
    expect(pagina.locator(".onde-vale")).to_contain_text("Toda a unidade")
    expect(pagina.get_by_label("Elaborador")).not_to_be_checked()
    expect(pagina.get_by_label("Publicador")).to_be_checked()

    # Num Processo só, os mais novos aparecem sem digitar.
    pagina.get_by_role("link", name="Mudar onde vale").click()
    pagina.get_by_role("link", name="Em um Processo Seletivo específico").click()
    pagina.get_by_role("link", name="PS-2027-061 Tutores a distância").click()
    pagina.get_by_label("Elaborador").check()
    assert not rola_de_lado(pagina)
    pagina.get_by_role("button", name="Conferir alterações").click()
    expect(pagina.locator(".dados-do-ato")).to_contain_text("Só no Processo PS-2027-061")
    pagina.get_by_label("Motivo").fill("Portaria nº 12/2027")
    pagina.get_by_role("button", name="Confirmar a alteração").click()
    expect(pagina.get_by_text("Papéis alterados")).to_be_visible()

    dela = Vinculo.objects.filter(pessoa=ana).order_by("papel")
    assert [(v.papel, v.processo_id) for v in dela] == [
        ("elaborador", processo.pk),
        ("publicador", None),
    ]
    pagina.goto(f"{jornada.servidor.url}/gestao/processos/{processo.pk}/")
    expect(pagina.get_by_text("já pode ser elaborado")).to_be_visible()
    assert pagina.evaluate("window.__violacoes") == []


def test_a_escolha_seguinte_espera_a_que_esta_a_caminho(jornada, processo):
    """Numa rede lenta, clicar no lugar antes de a pessoa voltar perdia a pessoa."""
    vincular(pessoa("bia", **BIA), "cefor", catalogo.ADMINISTRADOR_DE_ACESSOS)
    pessoa("ana", nome="Ana Paula da Silva", email="ana.silva@exemplo.test")
    pagina = jornada.pessoa()
    jornada.entrar(pagina, "bia", **BIA)
    pagina.goto(f"{jornada.servidor.url}/gestao/acessos/conceder")
    pagina.get_by_label("Nome ou e-mail da pessoa").press_sequentially("ana", delay=20)
    escolher = pagina.get_by_role("link", name="Escolher Ana Paula da Silva")
    expect(escolher).to_be_visible()
    # A resposta da primeira escolha fica presa até o caso soltar; as seguintes seguem.
    pedidas = []

    def segurar_a_primeira(rota):
        pedidas.append(rota)
        if len(pedidas) > 1:
            rota.continue_()

    pagina.route("**/acessos/conceder?*", segurar_a_primeira)
    escolher.click()
    expect(pagina.locator("#conceder")).to_have_class("htmx-request")
    na_unidade = pagina.get_by_role("link", name="Em toda a unidade")
    # Pelo teclado, que não respeita o CSS: a escolha não sai enquanto a outra está a caminho.
    na_unidade.press("Enter")
    pagina.wait_for_timeout(300)
    assert len(pedidas) == 1
    pedidas[0].continue_()
    na_unidade.click()
    expect(pagina.get_by_role("heading", name="O que pode fazer?")).to_be_visible()
    expect(pagina.locator(".pessoa-encontrada")).to_contain_text("Ana Paula da Silva")


def test_voltar_no_navegador_pede_a_pagina_de_novo(jornada, processo):
    vincular(pessoa("bia", **BIA), "cefor", catalogo.ADMINISTRADOR_DE_ACESSOS)
    pessoa("ana", nome="Ana Paula da Silva", email="ana.silva@exemplo.test")
    pagina = jornada.pessoa()
    jornada.entrar(pagina, "bia", **BIA)
    pagina.get_by_role("link", name="Acessos da unidade").click()
    pagina.get_by_role("link", name="Conceder ou alterar acesso").click()
    pagina.get_by_label("Nome ou e-mail da pessoa").press_sequentially("ana", delay=20)
    pagina.get_by_role("link", name="Escolher Ana Paula da Silva").click()
    expect(pagina.locator(".pessoa-encontrada")).to_contain_text("Ana Paula da Silva")
    pagina.get_by_role("link", name="Em toda a unidade").click()
    expect(pagina.get_by_role("heading", name="O que pode fazer?")).to_be_visible()

    pagina.go_back()
    expect(pagina.get_by_role("heading", name="Onde pode atuar?")).to_be_visible()
    expect(pagina.locator(".pessoa-encontrada")).to_contain_text("Ana Paula da Silva")
    # A moldura continua viva: o botão da barra ainda responde.
    antes = pagina.locator(".secoes-da-gestao").bounding_box()["width"]
    pagina.get_by_role("button", name="Recolher a barra lateral").click()
    pagina.wait_for_function(
        "(l) => document.querySelector('.secoes-da-gestao').getBoundingClientRect().width < l",
        arg=antes,
    )
    # Nome e e-mail de servidor não ficam guardados no navegador.
    guardado = pagina.evaluate("JSON.stringify([{...localStorage}, {...sessionStorage}])")
    assert "ana.silva" not in guardado


def _com_a_ana_escolhida(jornada):
    """A página aberta por quem administra os acessos, com a pessoa escolhida pelo teclado."""
    bia = pessoa("bia", **BIA)
    vincular(bia, "cefor", catalogo.ADMINISTRADOR_DE_ACESSOS)
    pessoa("ana", nome="Ana Paula da Silva", email="ana.silva@exemplo.test")
    pagina = jornada.pessoa()
    jornada.entrar(pagina, "bia", **BIA)
    pagina.goto(f"{jornada.servidor.url}/gestao/acessos/conceder")
    pagina.get_by_label("Nome ou e-mail da pessoa").press_sequentially("ana", delay=20)
    pagina.get_by_role("link", name="Escolher Ana Paula da Silva").press("Enter")
    expect(pagina.locator(".pessoa-encontrada")).to_contain_text("Ana Paula da Silva")
    return pagina, bia


def test_o_foco_vai_a_pergunta_que_falta(jornada, processo):
    pagina, _ = _com_a_ana_escolhida(jornada)
    expect(pagina.get_by_role("heading", name="Onde pode atuar?")).to_be_focused()
    pagina.get_by_role("link", name="Em um Processo Seletivo específico").press("Enter")
    expect(pagina.get_by_label("Código ou título do Processo")).to_be_focused()
    # Quem troca a pessoa volta à busca de pessoa, ainda que a de Processo esteja na tela.
    pagina.get_by_role("link", name="Trocar a pessoa").press("Enter")
    expect(pagina.get_by_label("Nome ou e-mail da pessoa")).to_be_focused()
    # E quem muda o lugar volta a ele, ainda que falte a pessoa.
    pagina.get_by_role("link", name="PS-2027-061 Tutores a distância").press("Enter")
    expect(pagina.get_by_label("Nome ou e-mail da pessoa")).to_be_focused()
    pagina.get_by_role("link", name="Mudar onde vale").press("Enter")
    expect(pagina.get_by_role("heading", name="Onde pode atuar?")).to_be_focused()


def test_a_recusa_sai_da_tela_quando_se_troca_a_pessoa(jornada, processo):
    pagina, _ = _com_a_ana_escolhida(jornada)
    pagina.get_by_role("link", name="Em toda a unidade").click()
    pagina.get_by_role("button", name="Conferir alterações").click()
    expect(pagina.get_by_role("alert")).to_contain_text("Nada mudou")
    pagina.get_by_role("link", name="Trocar a pessoa").click()
    expect(pagina.get_by_role("heading", name="Quem recebe o acesso?")).to_be_visible()
    expect(pagina.get_by_text("Nada mudou")).to_have_count(0)


def test_sem_sessao_a_escolha_leva_a_entrada(jornada, processo):
    """A resposta é a página de entrada, sem o quadro: trocá-lo por ela o apagava."""
    pagina, _ = _com_a_ana_escolhida(jornada)
    pagina.context.clear_cookies()
    pagina.get_by_role("link", name="Em toda a unidade").click()
    pagina.wait_for_url("**/gestao/identificar?proximo=*")
    expect(pagina.get_by_role("heading", name="Conceder ou alterar acesso")).to_have_count(0)
    # E a entrada devolve a pessoa à escolha que ela fez.
    assert "em%3Dunidade" in pagina.url


@pytest.mark.parametrize("escolha", ["clique", "busca"])
def test_a_escolha_recusada_mostra_o_motivo(jornada, processo, escolha):
    """O htmx não troca resposta de recusa, e o clique não fazia nada."""
    pagina, bia = _com_a_ana_escolhida(jornada)
    vincular(bia, "cefor", "gestor")
    if escolha == "busca":
        pagina.get_by_role("link", name="Em um Processo Seletivo específico").click()
        expect(pagina.locator("#sugeridos")).to_be_visible()
    RevogacaoDeVinculo.objects.create(
        vinculo=Vinculo.objects.get(pessoa=bia, papel=catalogo.ADMINISTRADOR_DE_ACESSOS),
        revogado_em=AGORA,
        revogado_por="fixture",
        motivo="deixou a função",
    )
    if escolha == "busca":
        pagina.get_by_label("Código ou título do Processo").press_sequentially("tut", delay=20)
    else:
        pagina.get_by_role("link", name="Em toda a unidade").click()
    expect(pagina.locator("main")).to_contain_text("conceder e revogar os acessos da unidade")
    expect(pagina.locator("#conceder")).to_have_count(0)
