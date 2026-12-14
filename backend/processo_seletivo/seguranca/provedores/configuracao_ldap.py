"""As regras da configuração do LDAP institucional, sem Django (186, FR-8819).

O boot de produção e o provedor em execução leem a configuração pelas mesmas regras. Antes, as
barreiras do `production.py` eram uma cópia mais frouxa das do provedor: uma URI com caminho ou um
nome de atributo com espaço passavam no boot e eram recusadas em cada entrada, e a gestão ficava
indisponível sem nenhuma mensagem na inicialização. Por isso este módulo não importa model nem
`settings`: ele roda enquanto as settings ainda estão sendo carregadas.

As regras se dividem em duas, de propósito. As de **configuração** dizem se o que foi declarado
pode valer; as de **arquivo** dizem se a CA e o segredo estão legíveis agora. Uma sessão aberta
depende só das primeiras (FR-8814): o segredo trocado na rotação (FR-8824), ou uma montagem que
oscila por um instante, recusa a próxima entrada, e não encerra a sessão de todo mundo.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

DEADLINE_SEGUNDOS = 10.0
NOME_LDAP = re.compile(r"^[A-Za-z][A-Za-z0-9-]*$")


@dataclass(frozen=True)
class ConfiguracaoLDAP:
    uris: tuple[str, ...]
    modo_tls: str
    ca_arquivo: str
    base_dn: str
    filtro_conta: str
    atributo_identificador: str
    atributo_nome: str
    atributo_email: str
    bind_dn: str
    bind_senha_arquivo: str
    timeout_conexao: float
    timeout_operacao: float


class ConfiguracaoRecusada(Exception):
    """A variável de ambiente que precisa ser corrigida — nunca o valor dela."""

    def __init__(self, variavel: str):
        super().__init__(variavel)
        self.variavel = variavel


def validar_configuracao(configuracao: ConfiguracaoLDAP) -> None:
    if configuracao.modo_tls not in {"ldaps", "starttls"}:
        raise ConfiguracaoRecusada("LDAP_IFES_MODO_TLS")
    if not configuracao.uris:
        raise ConfiguracaoRecusada("LDAP_IFES_URIS")
    esquema = "ldaps" if configuracao.modo_tls == "ldaps" else "ldap"
    for uri in configuracao.uris:
        try:
            lida = urlsplit(uri)
            lida.port  # noqa: B018 - porta não numérica levanta aqui, e não na primeira entrada
        except ValueError as erro:
            raise ConfiguracaoRecusada("LDAP_IFES_URIS") from erro
        if (
            lida.scheme != esquema
            or not lida.hostname
            or lida.username
            or lida.password
            or lida.query
            or lida.fragment
            or lida.path not in {"", "/"}
        ):
            raise ConfiguracaoRecusada("LDAP_IFES_URIS")
    if not configuracao.base_dn:
        raise ConfiguracaoRecusada("LDAP_IFES_BASE_DN")
    if not configuracao.bind_dn:
        raise ConfiguracaoRecusada("LDAP_IFES_BIND_DN")
    if configuracao.filtro_conta.count("%s") != 1:
        raise ConfiguracaoRecusada("LDAP_IFES_FILTRO_CONTA")
    for variavel, atributo in (
        ("LDAP_IFES_ATRIBUTO_IDENTIFICADOR", configuracao.atributo_identificador),
        ("LDAP_IFES_ATRIBUTO_NOME", configuracao.atributo_nome),
        ("LDAP_IFES_ATRIBUTO_EMAIL", configuracao.atributo_email),
    ):
        if not NOME_LDAP.fullmatch(atributo):
            raise ConfiguracaoRecusada(variavel)
    if not 0 < configuracao.timeout_conexao <= DEADLINE_SEGUNDOS:
        raise ConfiguracaoRecusada("LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS")
    if not 0 < configuracao.timeout_operacao <= DEADLINE_SEGUNDOS:
        raise ConfiguracaoRecusada("LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS")
    for variavel, arquivo in (
        ("LDAP_IFES_CA_ARQUIVO", configuracao.ca_arquivo),
        ("LDAP_IFES_BIND_SENHA_ARQUIVO", configuracao.bind_senha_arquivo),
    ):
        if not arquivo.strip():
            raise ConfiguracaoRecusada(variavel)


def validar_arquivos(configuracao: ConfiguracaoLDAP) -> None:
    """A CA e o segredo legíveis agora. `OSError` vira recusa: o arquivo pode sumir entre duas
    chamadas, na rotação, e isso não pode virar 500 na entrada."""
    for variavel, arquivo in (
        ("LDAP_IFES_CA_ARQUIVO", configuracao.ca_arquivo),
        ("LDAP_IFES_BIND_SENHA_ARQUIVO", configuracao.bind_senha_arquivo),
    ):
        try:
            caminho = Path(arquivo)
            if not caminho.is_file() or caminho.stat().st_size == 0:
                raise ConfiguracaoRecusada(variavel)
        except OSError as erro:
            raise ConfiguracaoRecusada(variavel) from erro
    # Secrets do Compose são somente leitura. No Docker Desktop o filesystem 9p ainda anuncia modo
    # 0777, embora recuse escrita; por isso a garantia combina bits e permissão efetiva.
    try:
        segredo = Path(configuracao.bind_senha_arquivo)
        gravavel = segredo.stat().st_mode & 0o022 and os.access(segredo, os.W_OK)
    except OSError as erro:
        raise ConfiguracaoRecusada("LDAP_IFES_BIND_SENHA_ARQUIVO") from erro
    if os.name != "nt" and gravavel:
        raise ConfiguracaoRecusada("LDAP_IFES_BIND_SENHA_ARQUIVO")
