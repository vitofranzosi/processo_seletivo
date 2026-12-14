import base64
import time

import ldap
import pytest
from django.test import override_settings

from processo_seletivo.seguranca.provedores.ldap_ifes import (
    CategoriaLDAP,
    ProvedorLDAPIfes,
)


def _configuracao(servidor, *, modo):
    return override_settings(
        LDAP_IFES_URIS=(servidor.ldaps_uri if modo == "ldaps" else servidor.ldap_uri,),
        LDAP_IFES_MODO_TLS=modo,
        LDAP_IFES_CA_ARQUIVO=servidor.ca,
        LDAP_IFES_BASE_DN=servidor.base_dn,
        LDAP_IFES_FILTRO_CONTA="(uid=%s)",
        LDAP_IFES_ATRIBUTO_IDENTIFICADOR="employeeNumber",
        LDAP_IFES_ATRIBUTO_NOME="displayName",
        LDAP_IFES_ATRIBUTO_EMAIL="mail",
        LDAP_IFES_BIND_DN=servidor.bind_dn,
        LDAP_IFES_BIND_SENHA_ARQUIVO=servidor.segredo,
        LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS=2,
        LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS=2,
    )


@pytest.mark.parametrize("modo", ["ldaps", "starttls"])
def test_canal_protegido_busca_e_bind_da_pessoa(servidor_ldap, modo):
    with _configuracao(servidor_ldap, modo=modo):
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="senha-ana")
    assert resultado.categoria == CategoriaLDAP.AUTENTICADA
    assert resultado.identidade.nome == "Ana Silva"
    assert resultado.identidade.email == "ana@example.test"
    assert resultado.identidade.identificador == base64.urlsafe_b64encode(
        b"identificador-estavel-ana"
    ).decode().rstrip("=")


def test_senha_incorreta_ambiguidade_e_injecao_sao_recusas_equivalentes(servidor_ldap):
    with _configuracao(servidor_ldap, modo="ldaps"):
        resultados = [
            ProvedorLDAPIfes().autenticar(login="ana", senha="incorreta"),
            ProvedorLDAPIfes().autenticar(login="duplicada", senha="senha-um"),
            ProvedorLDAPIfes().autenticar(login="ana*)(uid=*)", senha="senha-ana"),
        ]
    assert {resultado.categoria for resultado in resultados} == {CategoriaLDAP.RECUSADA}


@pytest.mark.parametrize("modo", ["ldaps", "starttls"])
def test_ca_nao_confiavel_recusa_sem_ultrapassar_o_deadline(servidor_ldap, modo):
    inicio = time.monotonic()
    with (
        _configuracao(servidor_ldap, modo=modo),
        override_settings(LDAP_IFES_CA_ARQUIVO="/etc/ssl/certs/ca-certificates.crt"),
    ):
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="senha-ana")

    # Antes aceitava as duas categorias, e escondia que no LDAPS a CA recusada saía `indisponivel`
    # (revisão do #601): agora o StartTLS acusa `CONNECT_ERROR`, e o LDAPS, a sondagem TLS.
    assert resultado.categoria == CategoriaLDAP.CONFIANCA_RECUSADA
    assert time.monotonic() - inicio <= 10


def test_conta_tecnica_le_os_minimos_mas_nao_escreve(servidor_ldap):
    ldap.set_option(ldap.OPT_X_TLS_CACERTFILE, servidor_ldap.ca)
    ldap.set_option(ldap.OPT_X_TLS_REQUIRE_CERT, ldap.OPT_X_TLS_DEMAND)
    ldap.set_option(ldap.OPT_X_TLS_NEWCTX, 0)
    conexao = ldap.initialize(servidor_ldap.ldaps_uri)
    try:
        conexao.simple_bind_s(servidor_ldap.bind_dn, "senha-servico")
        linhas = conexao.search_s(
            servidor_ldap.base_dn,
            ldap.SCOPE_SUBTREE,
            "(uid=ana)",
            ["employeeNumber", "displayName", "mail"],
        )
        assert len(linhas) == 1
        with pytest.raises(ldap.INSUFFICIENT_ACCESS):
            conexao.modify_s(
                "uid=ana,dc=example,dc=test",
                [(ldap.MOD_REPLACE, "mail", [b"alterado@example.test"])],
            )
    finally:
        conexao.unbind_s()


def test_renome_e_dados_mutaveis_preservam_identificador(servidor_ldap):
    with _configuracao(servidor_ldap, modo="ldaps"):
        antes = ProvedorLDAPIfes().autenticar(login="ana", senha="senha-ana")

    ldap.set_option(ldap.OPT_X_TLS_CACERTFILE, servidor_ldap.ca)
    ldap.set_option(ldap.OPT_X_TLS_REQUIRE_CERT, ldap.OPT_X_TLS_DEMAND)
    ldap.set_option(ldap.OPT_X_TLS_NEWCTX, 0)
    admin = ldap.initialize(servidor_ldap.ldaps_uri)
    try:
        admin.simple_bind_s(servidor_ldap.admin_dn, servidor_ldap.admin_senha)
        admin.rename_s(
            "uid=ana,dc=example,dc=test",
            "uid=ana.renomeada",
            delold=1,
        )
        admin.modify_s(
            "uid=ana.renomeada,dc=example,dc=test",
            [
                (ldap.MOD_REPLACE, "displayName", [b"Ana Atualizada"]),
                (ldap.MOD_REPLACE, "mail", [b"ana.atualizada@example.test"]),
            ],
        )
    finally:
        admin.unbind_s()

    with _configuracao(servidor_ldap, modo="ldaps"):
        depois = ProvedorLDAPIfes().autenticar(login="ana.renomeada", senha="senha-ana")
    assert depois.categoria == CategoriaLDAP.AUTENTICADA
    assert depois.identidade.identificador == antes.identidade.identificador
    assert depois.identidade.nome == "Ana Atualizada"
