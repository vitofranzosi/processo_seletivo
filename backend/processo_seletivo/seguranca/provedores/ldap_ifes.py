"""LDAP institucional direto, sem trazer autorização do diretório para o GPS (186)."""

from __future__ import annotations

import base64
import logging
import socket
import ssl
import time
import unicodedata
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from processo_seletivo.seguranca.autenticacao import IdentidadeAutenticada
from processo_seletivo.seguranca.provedores.configuracao_ldap import (
    DEADLINE_SEGUNDOS,
    ConfiguracaoLDAP,
    ConfiguracaoRecusada,
    validar_arquivos,
    validar_configuracao,
)

logger = logging.getLogger(__name__)

NOME_DO_PROVEDOR = "ifes-ad"
ATRIBUTO_DE_PRODUCAO = "objectGUID"


class CategoriaLDAP(str, Enum):
    AUTENTICADA = "autenticada"
    RECUSADA = "recusada"
    INDISPONIVEL = "indisponivel"
    CONFIANCA_RECUSADA = "confianca_recusada"
    CONFIGURACAO_RECUSADA = "configuracao_recusada"


@dataclass(frozen=True)
class ResultadoLDAP:
    categoria: CategoriaLDAP
    identidade: IdentidadeAutenticada | None = None


@dataclass(frozen=True)
class ResultadoDiagnosticoLDAP:
    aprovado: bool
    etapa: str | None = None
    categoria: CategoriaLDAP | None = None


class _FalhaLDAP(Exception):
    def __init__(self, categoria):
        self.categoria = categoria


def _configuracao(*, arquivos=True) -> ConfiguracaoLDAP:
    """A configuração declarada; com `arquivos`, também a CA e o segredo legíveis agora.

    A sessão aberta pede só a declaração (`arquivos=False`, FR-8814); a entrada e o diagnóstico,
    que vão usar os arquivos em seguida, pedem os dois.
    """
    try:
        configuracao = ConfiguracaoLDAP(
            uris=tuple(settings.LDAP_IFES_URIS),
            modo_tls=str(settings.LDAP_IFES_MODO_TLS),
            ca_arquivo=str(settings.LDAP_IFES_CA_ARQUIVO),
            base_dn=str(settings.LDAP_IFES_BASE_DN),
            filtro_conta=str(settings.LDAP_IFES_FILTRO_CONTA),
            atributo_identificador=str(settings.LDAP_IFES_ATRIBUTO_IDENTIFICADOR),
            atributo_nome=str(settings.LDAP_IFES_ATRIBUTO_NOME),
            atributo_email=str(settings.LDAP_IFES_ATRIBUTO_EMAIL),
            bind_dn=str(settings.LDAP_IFES_BIND_DN),
            bind_senha_arquivo=str(settings.LDAP_IFES_BIND_SENHA_ARQUIVO),
            timeout_conexao=float(settings.LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS),
            timeout_operacao=float(settings.LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS),
        )
        validar_configuracao(configuracao)
        if arquivos:
            validar_arquivos(configuracao)
    except (ConfiguracaoRecusada, TypeError, ValueError) as erro:
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA) from erro
    return configuracao


def _restante(deadline, teto):
    restante = deadline - time.monotonic()
    if restante <= 0:
        raise _FalhaLDAP(CategoriaLDAP.INDISPONIVEL)
    return min(float(teto), restante)


def _biblioteca():
    try:
        import ldap
        from ldap.filter import filter_format
    except ImportError as erro:  # pragma: no cover - a imagem e o CI impedem este estado
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA) from erro
    return ldap, filter_format


def _abrir(uri, configuracao, deadline, ldap):
    try:
        conexao = ldap.initialize(uri, bytes_mode=False)
    except Exception as erro:
        if isinstance(erro, getattr(ldap, "LDAPError", ())):
            raise _FalhaLDAP(CategoriaLDAP.INDISPONIVEL) from erro
        raise
    try:
        conexao.set_option(ldap.OPT_PROTOCOL_VERSION, ldap.VERSION3)
        conexao.set_option(ldap.OPT_REFERRALS, 0)
        conexao.set_option(
            ldap.OPT_NETWORK_TIMEOUT, _restante(deadline, configuracao.timeout_conexao)
        )
        conexao.set_option(ldap.OPT_X_TLS_CACERTFILE, configuracao.ca_arquivo)
        conexao.set_option(ldap.OPT_X_TLS_REQUIRE_CERT, ldap.OPT_X_TLS_DEMAND)
        conexao.set_option(ldap.OPT_X_TLS_NEWCTX, 0)
        if configuracao.modo_tls == "starttls":
            # O `OPT_NETWORK_TIMEOUT` só alcança o connect. Sem `OPT_TIMEOUT`, um servidor que
            # aceita a conexão e não responde à operação estendida prende o worker para sempre —
            # medido em 14/12: sem a opção o `start_tls_s` não voltou; com ela, `TIMEOUT` no prazo.
            conexao.set_option(ldap.OPT_TIMEOUT, _restante(deadline, configuracao.timeout_operacao))
            conexao.start_tls_s()
        return conexao
    except Exception as erro:
        # A conexão que não chegou a ser devolvida não tem quem a feche: com o prazo acima, a do
        # servidor mudo ficaria aberta até o coletor passar.
        _fechar(conexao)
        if isinstance(erro, _FalhaLDAP):
            raise
        if isinstance(erro, getattr(ldap, "LDAPError", ())):
            raise _FalhaLDAP(_categoria_da_abertura(erro, ldap)) from erro
        raise


def _categoria_da_abertura(erro, ldap):
    """Separa a rede que não respondeu do TLS que recusou (achado A-186-01 da validação guiada).

    No StartTLS a conexão TCP só acontece em `start_tls_s`, e tudo que falhava ali virava
    `confianca_recusada`: com o endpoint inalcançável, o log e o diagnóstico acusavam CA ou
    hostname, e o operador ia conferir certificado durante uma queda de rede. A libldap levanta
    `SERVER_DOWN` (ou `TIMEOUT`) quando não alcança o servidor, e `CONNECT_ERROR` quando o
    handshake TLS recusa.
    Qualquer outra recusa continua sendo de confiança: as duas categorias bloqueiam a entrada, e a
    dúvida não pode virar "tente de novo" sobre um certificado que não foi aceito.
    """
    rede = tuple(
        classe
        for classe in (getattr(ldap, "SERVER_DOWN", None), getattr(ldap, "TIMEOUT", None))
        if isinstance(classe, type)
    )
    if rede and isinstance(erro, rede):
        return CategoriaLDAP.INDISPONIVEL
    return CategoriaLDAP.CONFIANCA_RECUSADA


def _sondar_tls(uri, configuracao, deadline):
    """No LDAPS, diz se o certificado foi recusado; None quando o TLS se estabelece.

    `ldap.initialize` não conecta: no LDAPS a conexão e o handshake acontecem na primeira operação,
    e a libldap (GnuTLS na imagem) devolve `SERVER_DOWN` com `info` genérico tanto para CA ou
    hostname recusados quanto para rede fora — medido em 14/12. Sem esta sondagem, a CA errada
    aparecia como `indisponivel` no bind, e o operador ia atrás da rede ou da conta técnica. Ela
    refaz só o TCP e o handshake, com a mesma CA e o mesmo nome, e só depois de uma falha ou no
    diagnóstico; nenhum dado LDAP trafega. Resíduo aceito: se o `ssl` do Python aceitar um
    certificado que o GnuTLS recusa, a categoria continua `indisponivel`.
    """
    lida = urlsplit(uri)
    try:
        prazo = _restante(deadline, configuracao.timeout_conexao)
        # O TCP antes da CA: com a rede fora, a resposta é `indisponivel` qualquer que seja a CA.
        with socket.create_connection((lida.hostname, lida.port or 636), timeout=prazo) as bruto:
            contexto = ssl.create_default_context(cafile=configuracao.ca_arquivo)
            with contexto.wrap_socket(bruto, server_hostname=lida.hostname):
                return None
    except ssl.SSLError:
        # Antes de `OSError`, da qual é subclasse: CA ilegível, cadeia, nome ou protocolo.
        return CategoriaLDAP.CONFIANCA_RECUSADA
    except (OSError, _FalhaLDAP):
        return CategoriaLDAP.INDISPONIVEL


def _categoria_da_operacao(erro, uri, configuracao, deadline, ldap):
    """A categoria de uma `LDAPError` em bind ou busca, que no LDAPS pode ser o TLS da conexão."""
    if configuracao.modo_tls == "ldaps" and isinstance(erro, getattr(ldap, "SERVER_DOWN", ())):
        return _sondar_tls(uri, configuracao, deadline) or CategoriaLDAP.INDISPONIVEL
    return CategoriaLDAP.INDISPONIVEL


def _senha_tecnica(configuracao):
    try:
        senha = Path(configuracao.bind_senha_arquivo).read_text(encoding="utf-8").rstrip("\r\n")
    except OSError as erro:
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA) from erro
    if not senha:
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)
    return senha


def _bind(conexao, dn, senha, configuracao, deadline):
    """Executa o bind assíncrono para que o deadline alcance também essa operação."""
    mensagem = conexao.simple_bind(dn, senha)
    conexao.result3(
        mensagem,
        all=1,
        timeout=_restante(deadline, configuracao.timeout_operacao),
    )


def _fechar(conexao):
    if conexao is None:
        return
    try:
        conexao.unbind_s()
    except Exception:
        # O descritor já pode ter sido fechado pelo servidor; não há dado seguro a acrescentar ao
        # log, e uma falha de limpeza não pode substituir a categoria da tentativa.
        pass


def _localizar(configuracao, login, deadline, ldap, filter_format):
    ultima = CategoriaLDAP.INDISPONIVEL
    for indice, uri in enumerate(configuracao.uris, start=1):
        conexao = None
        try:
            conexao = _abrir(uri, configuracao, deadline, ldap)
            _bind(
                conexao,
                configuracao.bind_dn,
                _senha_tecnica(configuracao),
                configuracao,
                deadline,
            )
            filtro = filter_format(configuracao.filtro_conta, [login])
            atributos = [
                configuracao.atributo_identificador,
                configuracao.atributo_nome,
                configuracao.atributo_email,
            ]
            linhas = conexao.search_ext_s(
                configuracao.base_dn,
                ldap.SCOPE_SUBTREE,
                filtro,
                atributos,
                timeout=_restante(deadline, configuracao.timeout_operacao),
                sizelimit=2,
            )
            linhas = [linha for linha in linhas if linha[0]]
            if len(linhas) != 1:
                raise _FalhaLDAP(CategoriaLDAP.RECUSADA)
            return indice, uri, linhas[0]
        except _FalhaLDAP as erro:
            ultima = erro.categoria
            if erro.categoria in {
                CategoriaLDAP.RECUSADA,
                CategoriaLDAP.CONFIGURACAO_RECUSADA,
            }:
                raise
        except Exception as erro:
            if isinstance(erro, getattr(ldap, "INVALID_CREDENTIALS", ())):
                raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA) from erro
            if isinstance(erro, getattr(ldap, "SIZELIMIT_EXCEEDED", ())):
                # Três ou mais contas para o login: com `sizelimit=2` o servidor recusa a busca em
                # vez de devolver as linhas. É a mesma ambiguidade de duas linhas, e não queda —
                # tentar o próximo endpoint e responder 503 mandaria o operador atrás de rede.
                raise _FalhaLDAP(CategoriaLDAP.RECUSADA) from erro
            if not isinstance(erro, getattr(ldap, "LDAPError", ())):
                raise
            ultima = _categoria_da_operacao(erro, uri, configuracao, deadline, ldap)
        finally:
            _fechar(conexao)
        logger.warning(
            # A mensagem não afirma a causa: quem a diz é o `code` (A-186-01).
            "Endpoint LDAP institucional falhou antes da prova da pessoa",
            extra={"operation": "gestao.entrada_ldap", "code": ultima.value, "endpoint": indice},
        )
    raise _FalhaLDAP(ultima)


def _nome_do_atributo(chave):
    return (chave.decode("utf-8", "replace") if isinstance(chave, bytes) else chave).casefold()


def _valor_unico(atributos, nome):
    # O nome do atributo não distingue caixa no LDAP, e o servidor responde com a grafia dele
    # (`displayName` do AD para um `displayname` configurado): a busca exata recusava todo mundo.
    # Chaves que coincidem sem a caixa somam os valores, e a soma cai na recusa por ambiguidade.
    alvo = nome.casefold()
    valores = [
        valor
        for chave, lista in atributos.items()
        if _nome_do_atributo(chave) == alvo
        for valor in lista
    ]
    if len(valores) != 1 or not isinstance(valores[0], bytes) or not valores[0]:
        raise _FalhaLDAP(CategoriaLDAP.RECUSADA)
    return valores[0]


def _identidade(configuracao, linha):
    _dn, atributos = linha
    identificador = _valor_unico(atributos, configuracao.atributo_identificador)
    nome = _valor_unico(atributos, configuracao.atributo_nome)
    email = _valor_unico(atributos, configuracao.atributo_email)
    try:
        nome_texto = nome.decode("utf-8", errors="strict").strip()
        email_texto = email.decode("utf-8", errors="strict").strip()
    except UnicodeDecodeError as erro:
        raise _FalhaLDAP(CategoriaLDAP.RECUSADA) from erro
    if (
        not nome_texto
        or any(
            unicategoria.startswith("C") for unicategoria in map(unicodedata.category, nome_texto)
        )
        or (
            configuracao.atributo_identificador == ATRIBUTO_DE_PRODUCAO and len(identificador) != 16
        )
    ):
        raise _FalhaLDAP(CategoriaLDAP.RECUSADA)
    try:
        validate_email(email_texto)
    except ValidationError as erro:
        raise _FalhaLDAP(CategoriaLDAP.RECUSADA) from erro
    opaco = base64.urlsafe_b64encode(identificador).decode("ascii").rstrip("=")
    return IdentidadeAutenticada(NOME_DO_PROVEDOR, opaco, nome_texto, email_texto)


class ProvedorLDAPIfes:
    nome = NOME_DO_PROVEDOR
    modo = "credenciais"
    apenas_para_testes = False

    def configuracao_admitida(self):
        """A declaração, sem os arquivos: lida a cada requisição da gestão, ela decide se as
        sessões abertas continuam, e a rotação do segredo não pode encerrá-las (FR-8814)."""
        try:
            _configuracao(arquivos=False)
        except _FalhaLDAP:
            return False
        return True

    def autenticar(self, *, login, senha):
        inicio = time.monotonic()
        deadline = inicio + DEADLINE_SEGUNDOS
        if not login or not senha:
            return ResultadoLDAP(CategoriaLDAP.RECUSADA)
        try:
            configuracao = _configuracao()
            ldap, filter_format = _biblioteca()
            endpoint, uri, linha = _localizar(configuracao, login, deadline, ldap, filter_format)
            dn = linha[0]
            identidade = _identidade(configuracao, linha)
            conexao = None
            try:
                conexao = _abrir(uri, configuracao, deadline, ldap)
                _bind(conexao, dn, senha, configuracao, deadline)
            except _FalhaLDAP:
                raise
            except Exception as erro:
                if isinstance(erro, getattr(ldap, "INVALID_CREDENTIALS", ())):
                    return ResultadoLDAP(CategoriaLDAP.RECUSADA)
                if isinstance(erro, getattr(ldap, "LDAPError", ())):
                    raise _FalhaLDAP(
                        _categoria_da_operacao(erro, uri, configuracao, deadline, ldap)
                    ) from erro
                raise
            finally:
                _fechar(conexao)
            logger.info(
                "Entrada LDAP institucional autenticada",
                extra={
                    "operation": "gestao.entrada_ldap",
                    "code": "autenticada",
                    "endpoint": endpoint,
                    "duration_ms": round((time.monotonic() - inicio) * 1000),
                },
            )
            return ResultadoLDAP(CategoriaLDAP.AUTENTICADA, identidade)
        except _FalhaLDAP as erro:
            logger.warning(
                "Entrada LDAP institucional recusada",
                extra={
                    "operation": "gestao.entrada_ldap",
                    "code": erro.categoria.value,
                    "duration_ms": round((time.monotonic() - inicio) * 1000),
                },
            )
            return ResultadoLDAP(erro.categoria)


def verificar_endpoint(indice, uri):
    """Diagnóstico técnico sem consultar atributos nem senha de pessoa."""
    try:
        configuracao = _configuracao()
        ldap, _ = _biblioteca()
    except _FalhaLDAP as erro:
        return _falha_no_diagnostico(indice, "configuracao", erro.categoria)
    deadline = time.monotonic() + DEADLINE_SEGUNDOS
    conexao = None
    try:
        try:
            conexao = _abrir(uri, configuracao, deadline, ldap)
        except _FalhaLDAP as erro:
            return _falha_no_diagnostico(indice, "tls", erro.categoria)
        except Exception:
            return _falha_no_diagnostico(indice, "tls", CategoriaLDAP.INDISPONIVEL)
        if configuracao.modo_tls == "ldaps":
            # No LDAPS nada conectou ainda: sem a sondagem, "TLS válido" seria impresso sobre um
            # handshake que nunca aconteceu, e a CA errada apareceria só no bind.
            if categoria := _sondar_tls(uri, configuracao, deadline):
                return _falha_no_diagnostico(indice, "tls", categoria)
        try:
            _bind(
                conexao,
                configuracao.bind_dn,
                _senha_tecnica(configuracao),
                configuracao,
                deadline,
            )
        except _FalhaLDAP as erro:
            return _falha_no_diagnostico(indice, "bind_tecnico", erro.categoria)
        except Exception as erro:
            if isinstance(erro, getattr(ldap, "INVALID_CREDENTIALS", ())):
                categoria = CategoriaLDAP.CONFIGURACAO_RECUSADA
            elif isinstance(erro, getattr(ldap, "LDAPError", ())):
                categoria = _categoria_da_operacao(erro, uri, configuracao, deadline, ldap)
            else:
                categoria = CategoriaLDAP.INDISPONIVEL
            return _falha_no_diagnostico(indice, "bind_tecnico", categoria)
        try:
            conexao.search_ext_s(
                configuracao.base_dn,
                ldap.SCOPE_BASE,
                "(objectClass=*)",
                [],
                timeout=_restante(deadline, configuracao.timeout_operacao),
                sizelimit=1,
            )
        except _FalhaLDAP as erro:
            return _falha_no_diagnostico(indice, "base", erro.categoria)
        except Exception:
            return _falha_no_diagnostico(indice, "base", CategoriaLDAP.INDISPONIVEL)
        return ResultadoDiagnosticoLDAP(aprovado=True)
    finally:
        _fechar(conexao)


def _falha_no_diagnostico(indice, etapa, categoria):
    logger.warning(
        "Diagnóstico LDAP institucional falhou",
        extra={
            "operation": "gestao.diagnostico_ldap",
            "code": categoria.value,
            "endpoint": indice,
            "stage": etapa,
        },
    )
    return ResultadoDiagnosticoLDAP(
        aprovado=False,
        etapa=etapa,
        categoria=categoria,
    )
