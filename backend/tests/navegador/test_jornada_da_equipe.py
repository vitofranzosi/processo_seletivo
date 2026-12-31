"""A Equipe do Processo num navegador de verdade (250, SC-8400, SC-8401, SC-8402, SC-8404).

O que só o navegador mede: os **cliques** de cada jornada, a mudança por salvar que se vê, se desfaz
e se protege, as setas entre as células, a linha compacta do celular — e a CSP, em todas.
"""

import re

import pytest

pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador")

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402
from playwright.sync_api import expect  # noqa: E402

from processo_seletivo.avaliacoes.models import Atribuicao  # noqa: E402
from processo_seletivo.comissoes.models import (  # noqa: E402
    AlocacaoEtapa,
    Funcao,
    MembroComissao,
)
from tests.fixtures.andamento import certame_p1  # noqa: E402
from tests.fixtures.comissao import constituir  # noqa: E402
from tests.interface.conftest import identificar  # noqa: E402
from tests.navegador.test_jornada_da_pagina_do_processo import (  # noqa: E402
    OUVIR_A_CSP,
    rola_de_lado,
)
from tests.seguranca.apoio import pessoa  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)


class Pagina:
    """A tela aberta por alguém, contando os cliques que a pessoa dá."""

    def __init__(self, navegador, live_server, processo, quem, papeis, largura, altura):
        cliente = Client()
        identificar(cliente, quem, papeis)
        contexto = navegador.new_context(
            viewport={"width": largura, "height": altura}, locale="pt-BR"
        )
        sessao = cliente.cookies["sessionid"].value
        contexto.add_cookies([{"name": "sessionid", "value": sessao, "url": live_server.url}])
        contexto.add_init_script(OUVIR_A_CSP)
        self.tela = contexto.new_page()
        self.cliques = 0
        self.tela.goto(live_server.url + reverse("interface:comissao", args=[processo.id]))

    def clicar(self, alvo):
        alvo.click()
        self.cliques += 1

    def procurar(self, texto, nome):
        self.tela.locator("#termo").press_sequentially(texto, delay=20)
        self.clicar(self.tela.locator("#achadas button", has_text=nome).first)

    def conferir(self):
        assert self.tela.evaluate("window.__violacoes") == []
        assert not rola_de_lado(self.tela)


@pytest.fixture
def abrir(navegador, live_server, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True

    def _abrir(processo, quem="carlos", papeis=("gestor",), largura=1280, altura=900):
        return Pagina(navegador, live_server, processo, quem, list(papeis), largura, altura)

    return _abrir


def test_montar_a_equipe_em_seis_cliques(abrir, processo_a, edital_a):
    """SC-8400: três pessoas, a presidência e as Etapas, sem sair da página."""
    for i, nome in enumerate(("Ana Costa", "Bia Reis", "Caio Lima")):
        pessoa(f"prov-{i}", nome=nome, email=f"{nome.split()[0].lower()}@ifes.edu.br")
    p = abrir(processo_a)
    for nome in ("Ana Costa", "Bia Reis", "Caio Lima"):
        p.procurar(nome[:3], nome)
        expect(p.tela.locator(".equipe-escolhidas tr", has_text=nome)).to_be_visible()
    p.clicar(p.tela.locator(".equipe-escolhidas tr", has_text="Ana").get_by_label("Preside"))
    p.clicar(p.tela.get_by_role("button", name="Marcar todas"))
    expect(p.tela.get_by_role("button", name="Desmarcar todas")).to_be_visible()
    p.conferir()
    p.clicar(p.tela.get_by_role("button", name="Adicionar 3 pessoas"))
    expect(p.tela.locator(".sucesso")).to_contain_text("3 pessoas na equipe")
    p.conferir()

    assert p.cliques == 6
    assert MembroComissao.objects.get(funcao=Funcao.PRESIDENTE).display_label == "Ana Costa"
    assert AlocacaoEtapa.objects.filter(ativo=True).count() == 4  # duas pessoas × duas Etapas


@pytest.fixture
def p1(gestor, api_client, manager_headers, process_payload, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    return certame_p1(gestor, api_client, manager_headers, process_payload)


def test_trocar_um_avaliador_em_quatro_cliques(abrir, p1):
    """SC-8401: com trabalho em andamento, e nenhuma avaliação fica parada em silêncio."""
    rita = pessoa("prov-rita", nome="Rita Salgado", email="rita@ifes.edu.br")
    p = abrir(p1["processo"], "maria", ())
    p.clicar(p.tela.get_by_role("link", name="Alterar joao"))
    # As três opções primeiro, e nenhum formulário aberto antes da escolha.
    expect(p.tela.locator(".equipe-opcao")).to_have_count(3)
    expect(p.tela.locator("#termo")).to_be_hidden()
    p.conferir()
    p.clicar(p.tela.locator(".equipe-opcao > summary"))
    p.procurar("rita", "Rita Salgado")
    expect(p.tela.locator(".equipe-consequencia")).to_contain_text(
        "2 avaliações pendentes passam a Rita Salgado"
    )
    p.conferir()
    p.clicar(p.tela.get_by_role("button", name="Substituir por Rita Salgado"))
    expect(p.tela.locator(".sucesso")).to_contain_text("Rita Salgado assumiu as atribuições")

    assert p.cliques == 4
    assert {a.membro.identity_subject for a in Atribuicao.objects.filter(ativo=True)} == {
        rita.username
    }


def test_a_mudanca_por_salvar_se_ve_se_desfaz_e_se_protege(abrir, p1):
    """FR-15310, FR-15311 e SC-8404."""
    p = abrir(p1["processo"], "maria", ())
    primeira = p.tela.locator(".marca input").first
    primeira.focus()
    p.tela.keyboard.press("Space")
    aviso = p.tela.locator("[data-mudancas]")
    expect(aviso).to_have_text("1 mudança por salvar")
    expect(p.tela.locator(".marca.mudou")).to_have_count(1)

    # As setas andam pela matriz, e não rolam a página.
    p.tela.keyboard.press("ArrowDown")
    rotulo = "document.activeElement.getAttribute('aria-label')"
    assert p.tela.evaluate(rotulo).startswith("joao em ")
    p.tela.keyboard.press("ArrowUp")
    assert p.tela.evaluate(rotulo).startswith("maria em ")

    # Trocar de vista é sair: o navegador pergunta, e ficar mantém a mudança.
    avisos = []
    p.tela.once("dialog", lambda d: (avisos.append(d.type), d.dismiss()))
    p.tela.get_by_role("link", name="Responsabilidades").click()
    p.tela.wait_for_timeout(200)
    assert avisos == ["beforeunload"]
    expect(aviso).to_have_text("1 mudança por salvar")

    p.tela.get_by_role("button", name="Desfazer").click()
    expect(p.tela.locator(".marca.mudou")).to_have_count(0)
    expect(aviso).to_have_text("")

    # "Marcar" só marca, e menos quem preside; quem grava é o Salvar, e salvar não pergunta nada.
    antes = AlocacaoEtapa.objects.filter(ativo=True).count()
    coluna = p.tela.locator("[data-coluna]").first
    expect(coluna).to_have_text("Marcar")
    coluna.click()
    expect(coluna).to_have_text("Limpar")
    expect(p.tela.locator("tr[data-preside] .marca input").first).not_to_be_checked()
    expect(aviso).to_have_text(re.compile(r"mudanças? por salvar"))
    assert AlocacaoEtapa.objects.filter(ativo=True).count() == antes
    p.tela.get_by_role("button", name="Salvar alterações").click()
    expect(p.tela.locator(".sucesso")).to_contain_text("Alterações salvas.")
    assert AlocacaoEtapa.objects.filter(ativo=True).count() > antes
    p.conferir()


def test_no_celular_cada_pessoa_e_uma_linha(abrir, gestor, p1):
    """FR-15326 e SC-8402: 26 pessoas em menos da metade dos 7.300 px do protótipo."""
    constituir(
        gestor,
        p1["processo"],
        [(f"pessoa.{i:02d}", Funcao.MEMBRO) for i in range(24)],
        prefixo="celular-250-0000",
    )
    p = abrir(p1["processo"], "maria", (), largura=375, altura=812)
    expect(p.tela.locator(".equipe-matriz tbody tr")).to_have_count(26)
    assert p.tela.evaluate("document.documentElement.scrollHeight") <= 3650
    p.conferir()

    linha = p.tela.locator(".equipe-matriz tbody tr", has_text="joao")
    expect(linha.locator(".marca").first).to_be_hidden()
    abrir_linha = linha.get_by_role("button", name="Ver a atuação de joao")
    abrir_linha.focus()
    p.tela.keyboard.press("Enter")
    expect(abrir_linha).to_have_attribute("aria-expanded", "true")
    expect(linha.locator(".marca").first).to_be_visible()
    p.conferir()
