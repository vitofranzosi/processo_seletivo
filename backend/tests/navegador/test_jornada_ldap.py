"""Jornada do formulário LDAP direto; o diretório é controlado e nunca institucional."""

import pytest

sync_api = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador")
expect = sync_api.expect

from processo_seletivo.seguranca import acessos as catalogo  # noqa: E402
from processo_seletivo.seguranca.autenticacao import (  # noqa: E402
    IdentidadeAutenticada,
    resolver_pessoa,
)
from processo_seletivo.seguranca.models import IdentidadeExterna, Vinculo  # noqa: E402
from processo_seletivo.seguranca.provedores.ldap_ifes import (  # noqa: E402
    CategoriaLDAP,
    ResultadoLDAP,
)
from tests.fixtures.provedor_ldap import CAMINHO, ProvedorLDAPControlado  # noqa: E402
from tests.seguranca.apoio import vincular  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def ldap_controlado(settings):
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = CAMINHO
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.LDAP_IFES_LIMITE_LOGIN = 5
    settings.LDAP_IFES_LIMITE_ORIGEM = 30
    settings.LDAP_IFES_JANELA_SEGUNDOS = 900
    ProvedorLDAPControlado.limpar()
    yield
    ProvedorLDAPControlado.limpar()


def test_ldap_e_demonstracao_coexistem_sem_cruzar_identidade(navegador, live_server):
    contexto_ldap = navegador.new_context(viewport={"width": 375, "height": 812})
    contexto_demo = navegador.new_context(viewport={"width": 1280, "height": 900})
    ldap = contexto_ldap.new_page()
    demo = contexto_demo.new_page()
    erros_de_csp = []
    ldap.on(
        "console",
        lambda mensagem: erros_de_csp.append(mensagem.text)
        if "Content Security Policy" in mensagem.text
        else None,
    )
    ProvedorLDAPControlado.resultado = ResultadoLDAP(
        CategoriaLDAP.AUTENTICADA,
        IdentidadeAutenticada("ifes-ad", "id-navegador", "Nádia LDAP", "nadia@example.test"),
    )
    try:
        ldap.goto(f"{live_server.url}/gestao/identificar")
        expect(ldap.get_by_role("link", name="Entrar com a conta institucional")).to_be_visible()
        expect(ldap.get_by_role("link", name="Acessar ambiente de demonstração")).to_be_visible()
        ldap.get_by_role("link", name="Entrar com a conta institucional").click()
        expect(ldap.get_by_role("heading", name="Conta institucional")).to_be_visible()
        ldap.keyboard.press("Tab")
        ldap.get_by_label("Login institucional").fill("nadia")
        ldap.get_by_label("Senha institucional").fill("senha-sentinela-navegador")
        ldap.get_by_role("button", name="Entrar com a conta institucional").click()
        expect(ldap.get_by_role("heading", name="Sem acesso vigente")).to_be_visible()
        expect(ldap.get_by_text("Nádia LDAP")).to_be_visible()
        largura = ldap.evaluate(
            """() => ({
                viewport: document.documentElement.clientWidth,
                documento: document.documentElement.scrollWidth,
                excedentes: [...document.querySelectorAll('body *')]
                    .map((elemento) => ({
                        seletor: elemento.className || elemento.tagName,
                        direita: elemento.getBoundingClientRect().right,
                        largura: elemento.getBoundingClientRect().width,
                    }))
                    .filter((caixa) => caixa.direita > document.documentElement.clientWidth + 0.5),
            })"""
        )
        assert largura["documento"] <= largura["viewport"], largura

        demo.goto(f"{live_server.url}/gestao/identificar")
        demo.get_by_role("link", name="Acessar ambiente de demonstração").click()
        demo.get_by_role("button", name="Elaborador", exact=False).first.click()
        expect(demo.get_by_text("Elaborador").first).to_be_visible()

        assert IdentidadeExterna.objects.count() == 1
        assert Vinculo.objects.count() == 0
        assert erros_de_csp == []
    finally:
        contexto_ldap.close()
        contexto_demo.close()


def _entrar_com_ldap(pagina, live_server, identidade, login):
    ProvedorLDAPControlado.resultado = ResultadoLDAP(CategoriaLDAP.AUTENTICADA, identidade)
    pagina.goto(f"{live_server.url}/gestao/identificar")
    pagina.get_by_role("link", name="Entrar com a conta institucional").click()
    pagina.get_by_label("Login institucional").fill(login)
    pagina.get_by_label("Senha institucional").fill("senha-sentinela-navegador")
    pagina.get_by_role("button", name="Entrar com a conta institucional").click()


def test_jornada_ldap_completa_da_concessao_ate_a_saida(navegador, live_server):
    carlos = resolver_pessoa(
        IdentidadeAutenticada(
            "ifes-ad", "id-carlos-navegador", "Carlos Admin", "carlos@example.test"
        )
    )[0]
    vincular(carlos, "cefor", catalogo.ADMINISTRADOR_DE_ACESSOS)
    rita = resolver_pessoa(
        IdentidadeAutenticada("ifes-ad", "id-rita-navegador", "Rita Reitoria", "rita@example.test")
    )[0]
    vincular(
        rita,
        catalogo.ESCOPO_INSTITUCIONAL,
        catalogo.ADMINISTRADOR_INSTITUCIONAL,
    )
    nadia = IdentidadeAutenticada(
        "ifes-ad", "id-nadia-ciclo", "Nádia LDAP", "nadia.ciclo@example.test"
    )
    contextos = []

    def nova_pagina():
        contexto = navegador.new_context(viewport={"width": 1280, "height": 900})
        contextos.append(contexto)
        pagina = contexto.new_page()
        return pagina

    pessoa, administrador, institucional = nova_pagina(), nova_pagina(), nova_pagina()
    try:
        _entrar_com_ldap(pessoa, live_server, nadia, "nadia")
        expect(pessoa.get_by_role("heading", name="Sem acesso vigente")).to_be_visible()

        _entrar_com_ldap(
            administrador,
            live_server,
            IdentidadeAutenticada(
                "ifes-ad", "id-carlos-navegador", "Carlos Admin", "carlos@example.test"
            ),
            "carlos",
        )
        administrador.get_by_role("link", name="Acessos da unidade").click()
        administrador.get_by_role("link", name="Conceder ou alterar acesso").click()
        administrador.get_by_label("Nome ou e-mail da pessoa").fill("nadia.ciclo")
        administrador.get_by_role("button", name="Buscar").click()
        administrador.get_by_role("link", name="Escolher Nádia LDAP").click()
        expect(administrador.get_by_role("link", name="Trocar a pessoa")).to_be_visible()
        administrador.get_by_role("link", name="Em toda a unidade").click()
        administrador.get_by_label("Elaborador").check()
        administrador.get_by_role("button", name="Conferir alterações").click()
        administrador.get_by_label("Motivo").fill("Teste guiado automatizado da 186")
        administrador.get_by_role("button", name="Confirmar a alteração").click()
        expect(administrador.get_by_text("Papéis alterados")).to_be_visible()

        pessoa.goto(f"{live_server.url}/gestao/")
        expect(pessoa.locator(".nome-da-pessoa")).to_contain_text("Elaborador")
        pessoa.get_by_role("link", name="Processos Seletivos").first.click()
        expect(pessoa.locator(".nome-da-pessoa")).to_contain_text("Nádia LDAP")

        administrador.get_by_role("link", name="Alterar os papéis de Nádia LDAP").click()
        administrador.get_by_label("Elaborador").uncheck()
        administrador.get_by_role("button", name="Conferir alterações").click()
        administrador.get_by_label("Motivo").fill("Fim da concessão de prova")
        administrador.get_by_role("button", name="Confirmar a alteração").click()
        expect(administrador.get_by_text("Papéis alterados")).to_be_visible()
        pessoa.get_by_role("link", name="Processos Seletivos").first.click()
        expect(pessoa.get_by_role("heading", name="Sem acesso vigente")).to_be_visible()

        _entrar_com_ldap(
            institucional,
            live_server,
            IdentidadeAutenticada(
                "ifes-ad", "id-rita-navegador", "Rita Reitoria", "rita@example.test"
            ),
            "rita",
        )
        institucional.get_by_role("link", name="Administração de acessos").click()
        institucional.get_by_role("link", name="Suspender ou reativar pessoas").click()
        institucional.get_by_label("Nome ou e-mail da pessoa").fill("nadia.ciclo")
        institucional.get_by_role("button", name="Buscar").click()
        institucional.get_by_role("button", name="Suspender Nádia LDAP").click()
        institucional.get_by_label("Motivo").fill("Suspensão de prova da 186")
        institucional.get_by_role("button", name="Confirmar a suspensão").click()
        expect(institucional.get_by_text("Pessoa suspensa")).to_be_visible()

        pessoa.goto(f"{live_server.url}/gestao/")
        expect(pessoa.get_by_role("heading", name="Bem-vindo à gestão")).to_be_visible()
        institucional.get_by_role("button", name="Reativar Nádia LDAP").click()
        institucional.get_by_label("Motivo").fill("Fim da suspensão de prova")
        institucional.get_by_role("button", name="Confirmar a reativação").click()
        expect(institucional.get_by_text("Pessoa reativada")).to_be_visible()

        _entrar_com_ldap(pessoa, live_server, nadia, "nadia")
        expect(pessoa.get_by_role("heading", name="Sem acesso vigente")).to_be_visible()
        pessoa.get_by_role("button", name="Sair").click()
        expect(pessoa.get_by_role("heading", name="Bem-vindo à gestão")).to_be_visible()
        pessoa.goto(f"{live_server.url}/gestao/")
        expect(pessoa.get_by_role("heading", name="Bem-vindo à gestão")).to_be_visible()
    finally:
        for contexto in contextos:
            contexto.close()
