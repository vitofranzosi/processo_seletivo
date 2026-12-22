from datetime import timedelta

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.autenticacao import IdentidadeAutenticada, resolver_pessoa
from processo_seletivo.seguranca.models import (
    IdentidadeExterna,
    ReservaDeTentativaInstitucional,
)
from processo_seletivo.seguranca.provedores.ldap_ifes import CategoriaLDAP, ResultadoLDAP
from tests.fixtures.provedor_ldap import CAMINHO, ProvedorLDAPControlado
from tests.seguranca.apoio import vincular

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def provedor(settings):
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = CAMINHO
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.LDAP_IFES_LIMITE_LOGIN = 5
    settings.LDAP_IFES_LIMITE_ORIGEM = 30
    settings.LDAP_IFES_JANELA_SEGUNDOS = 900
    ProvedorLDAPControlado.limpar()
    yield
    ProvedorLDAPControlado.limpar()


def _estado(client):
    resposta = client.get(reverse("interface:entrar-institucional"))
    return resposta, client.session[identidade.CHAVE_ESTADO_INSTITUCIONAL]["estado"]


def test_formulario_nao_ecoa_credencial_e_entrada_valida_cria_pessoa(client):
    resposta, state = _estado(client)
    sessao_antes = client.session.session_key
    assert resposta.status_code == 200
    assert b'autocomplete="username"' in resposta.content
    assert b'autocomplete="current-password"' in resposta.content

    autenticada = IdentidadeAutenticada("ifes-ad", "opaco-1", "Ana", "ana@example.test")
    ProvedorLDAPControlado.resultado = ResultadoLDAP(CategoriaLDAP.AUTENTICADA, autenticada)
    resposta = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": " ANA ", "senha": "sentinela-da-senha"},
        REMOTE_ADDR="192.0.2.10",
    )
    assert resposta.status_code == 302
    externa = IdentidadeExterna.objects.select_related("pessoa").get(
        provedor="ifes-ad", identificador="opaco-1"
    )
    assert externa.pessoa.has_usable_password() is False
    assert externa.pessoa.groups.count() == 0
    assert ProvedorLDAPControlado.chamadas == [("ana", "sentinela-da-senha")]
    assert client.session[identidade.CHAVE_SESSAO]["origem"] == identidade.ORIGEM_INSTITUCIONAL
    assert client.session.session_key != sessao_antes


# O login sentinela tem ponto, que nem o token de CSRF nem o `state` usam: com "ana", o sorteio de um
# deles continha as três letras de vez em quando, e a página parecia ecoar o login (CI de 22/12).
@pytest.mark.parametrize(
    "login,senha",
    [("", "senha-sentinela-186"), ("ana.sentinela", ""), ("a\x00b", "senha-sentinela-186")],
)
def test_entrada_invalida_para_antes_da_reserva_e_do_ldap(client, login, senha):
    _, state = _estado(client)
    resposta = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": login, "senha": senha},
    )
    assert resposta.status_code == 422
    assert ProvedorLDAPControlado.chamadas == []
    assert ReservaDeTentativaInstitucional.objects.count() == 0
    if login:
        assert login.encode(errors="ignore") not in resposta.content
    if senha:
        assert senha.encode(errors="ignore") not in resposta.content


def test_credencial_recusada_e_neutra_e_emite_estado_novo(client):
    _, state = _estado(client)
    resposta = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "nao.existe", "senha": "incorreta"},
    )
    assert resposta.status_code == 422
    assert b"N\xc3\xa3o foi poss\xc3\xadvel entrar com os dados informados" in resposta.content
    assert b"nao.existe" not in resposta.content
    assert b"incorreta" not in resposta.content
    novo = client.session[identidade.CHAVE_ESTADO_INSTITUCIONAL]["estado"]
    assert novo != state


def test_estado_expirado_e_consumido_sem_reserva_ou_ldap(client):
    _, state = _estado(client)
    sessao = client.session
    ida = sessao[identidade.CHAVE_ESTADO_INSTITUCIONAL]
    ida["emitido_em"] = (timezone.now() - timedelta(minutes=10)).timestamp()
    sessao[identidade.CHAVE_ESTADO_INSTITUCIONAL] = ida
    sessao.save()
    resposta = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "senha"},
    )
    assert resposta.status_code == 403
    assert identidade.CHAVE_ESTADO_INSTITUCIONAL not in client.session
    assert ProvedorLDAPControlado.chamadas == []
    assert ReservaDeTentativaInstitucional.objects.count() == 0


def test_estado_repetido_e_de_outra_sessao_param_antes_do_ldap(client):
    _, state = _estado(client)
    outra = Client()
    resposta = outra.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "senha-sentinela"},
    )
    assert resposta.status_code == 403
    resposta = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "senha-sentinela"},
    )
    assert resposta.status_code == 422
    resposta = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "senha-sentinela"},
    )
    assert resposta.status_code == 403
    assert len(ProvedorLDAPControlado.chamadas) == 1


def test_post_sem_csrf_e_recusado_antes_da_reserva():
    client = Client(enforce_csrf_checks=True)
    _, state = _estado(client)
    resposta = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "senha-sentinela"},
    )
    assert resposta.status_code == 403
    assert ProvedorLDAPControlado.chamadas == []
    assert ReservaDeTentativaInstitucional.objects.count() == 0


def test_limite_responde_429_sem_nova_chamada(client, settings):
    settings.LDAP_IFES_LIMITE_LOGIN = 1
    _, state = _estado(client)
    primeira = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "errada"},
    )
    assert primeira.status_code == 422
    _, state = _estado(client)
    segunda = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "errada"},
    )
    assert segunda.status_code == 429
    assert int(segunda["Retry-After"]) > 0
    assert len(ProvedorLDAPControlado.chamadas) == 1


def test_sessao_aberta_nao_consulta_ldap_durante_indisponibilidade(client):
    _, state = _estado(client)
    autenticada = IdentidadeAutenticada("ifes-ad", "opaco-sessao", "Ana", "ana@example.test")
    ProvedorLDAPControlado.resultado = ResultadoLDAP(CategoriaLDAP.AUTENTICADA, autenticada)
    client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "senha-sentinela"},
    )
    chamadas = list(ProvedorLDAPControlado.chamadas)
    ProvedorLDAPControlado.resultado = ResultadoLDAP(CategoriaLDAP.INDISPONIVEL)

    client.get(reverse("interface:lista"))

    assert ProvedorLDAPControlado.chamadas == chamadas
    assert identidade.CHAVE_SESSAO in client.session


def test_rotacao_do_segredo_nao_encerra_a_sessao_aberta(client, settings, tmp_path):
    """Revisão do #601: a sessão lia a CA e o segredo a cada requisição (FR-8814, FR-8824).

    Com o provedor real configurado e os dois arquivos ausentes — o instante da rotação, ou uma
    montagem que oscila —, a sessão aberta continua; só a próxima entrada é recusada.
    """
    from processo_seletivo.seguranca.autenticacao import CAMINHO_PROVEDOR_LDAP
    from processo_seletivo.seguranca.provedores.ldap_ifes import ProvedorLDAPIfes

    _, state = _estado(client)
    autenticada = IdentidadeAutenticada("ifes-ad", "opaco-rotacao", "Ana", "ana@example.test")
    ProvedorLDAPControlado.resultado = ResultadoLDAP(CategoriaLDAP.AUTENTICADA, autenticada)
    client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "senha-sentinela"},
    )
    assert identidade.CHAVE_SESSAO in client.session

    settings.GESTAO_PROVEDOR_INSTITUCIONAL = CAMINHO_PROVEDOR_LDAP
    settings.LDAP_IFES_URIS = ("ldaps://ldap.example.test",)
    settings.LDAP_IFES_MODO_TLS = "ldaps"
    settings.LDAP_IFES_BASE_DN = "dc=example,dc=test"
    settings.LDAP_IFES_BIND_DN = "cn=servico,dc=example,dc=test"
    settings.LDAP_IFES_FILTRO_CONTA = "(uid=%s)"
    settings.LDAP_IFES_ATRIBUTO_IDENTIFICADOR = "objectGUID"
    settings.LDAP_IFES_ATRIBUTO_NOME = "displayName"
    settings.LDAP_IFES_ATRIBUTO_EMAIL = "mail"
    settings.LDAP_IFES_CA_ARQUIVO = str(tmp_path / "ca-em-rotacao.pem")
    settings.LDAP_IFES_BIND_SENHA_ARQUIVO = str(tmp_path / "senha-em-rotacao")

    resposta = client.get(reverse("interface:lista"))

    # Sem vínculo, a pessoa autenticada vai a "Sem acesso" — e não à entrada, que é o destino de
    # quem teve a sessão encerrada.
    assert resposta.status_code == 302
    assert resposta.url.endswith("/sem-acesso")
    assert identidade.CHAVE_SESSAO in client.session
    assert "_auth_user_id" in client.session
    assert (
        ProvedorLDAPIfes().autenticar(login="ana", senha="x").categoria
        == CategoriaLDAP.CONFIGURACAO_RECUSADA
    )


def test_retorno_da_106_e_recusado_no_modo_de_credenciais_sem_consumir_o_estado(client):
    """Revisão do #601: o `state` do formulário LDAP chegava a um `concluir` inexistente (500)."""
    _, state = _estado(client)

    resposta = client.get(reverse("interface:retorno-institucional"), {"state": state})

    assert resposta.status_code == 403
    assert client.session[identidade.CHAVE_ESTADO_INSTITUCIONAL]["estado"] == state
    assert ProvedorLDAPControlado.chamadas == []


def test_remover_o_metodo_em_execucao_encerra_sessao_institucional(client, settings):
    _, state = _estado(client)
    autenticada = IdentidadeAutenticada("ifes-ad", "opaco-removido", "Ana", "ana@example.test")
    ProvedorLDAPControlado.resultado = ResultadoLDAP(CategoriaLDAP.AUTENTICADA, autenticada)
    client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "senha-sentinela"},
    )
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = ""

    client.get(reverse("interface:lista"))

    assert identidade.CHAVE_SESSAO not in client.session
    assert "_auth_user_id" not in client.session


def _entrar_pelo_ldap(client, identificador):
    _, state = _estado(client)
    autenticada = IdentidadeAutenticada("ifes-ad", identificador, "Ana", "ana@example.test")
    ProvedorLDAPControlado.resultado = ResultadoLDAP(CategoriaLDAP.AUTENTICADA, autenticada)
    client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "ana", "senha": "senha-sentinela"},
    )
    return autenticada


def test_sessao_institucional_nao_e_anunciada_como_demonstracao(client):
    """Com o seletor e o LDAP juntos (homologação), o aviso é da sessão, e não do ambiente.

    Achado na homologação de 15/12/2026: quem entrava pelo LDAP lia na lista que a identidade
    "foi escolhida manualmente e não vem do diretório institucional".
    """
    autenticada = IdentidadeAutenticada("ifes-ad", "opaco-aviso", "Ana", "ana@example.test")
    vincular(resolver_pessoa(autenticada)[0], "cefor", "gestor")
    _entrar_pelo_ldap(client, "opaco-aviso")

    lista = client.get(reverse("interface:lista"))

    assert lista.status_code == 200
    assert "Ambiente de demonstração" not in lista.content.decode()


def test_sem_acesso_da_sessao_institucional_nao_traz_o_selo_de_demonstracao(client):
    _entrar_pelo_ldap(client, "opaco-sem-vinculo")

    pagina = client.get(reverse("interface:lista"), follow=True)

    assert pagina.redirect_chain, "sem vínculo, a lista leva a Sem acesso"
    assert "Ambiente de demonstração" not in pagina.content.decode()


def test_pagina_de_acesso_sem_sessao_continua_anunciando_a_demonstracao(client):
    pagina = client.get(reverse("interface:identificar"))

    assert "Ambiente de demonstração" in pagina.content.decode()
