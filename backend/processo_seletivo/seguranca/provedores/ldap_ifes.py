"""LDAP institucional direto, sem trazer autorização do diretório para o GPS (184)."""

from __future__ import annotations

import base64
import logging
import os
import re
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

logger = logging.getLogger(__name__)

NOME_DO_PROVEDOR = "ifes-ad"
ATRIBUTO_DE_PRODUCAO = "objectGUID"
DEADLINE_SEGUNDOS = 10.0
_NOME_LDAP = re.compile(r"^[A-Za-z][A-Za-z0-9-]*$")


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


class _FalhaLDAP(Exception):
    def __init__(self, categoria):
        self.categoria = categoria


def _configuracao() -> ConfiguracaoLDAP:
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
    _validar(configuracao)
    return configuracao


def _validar(configuracao):
    if not configuracao.uris or configuracao.modo_tls not in {"ldaps", "starttls"}:
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)
    esquema = "ldaps" if configuracao.modo_tls == "ldaps" else "ldap"
    for uri in configuracao.uris:
        lida = urlsplit(uri)
        if (
            lida.scheme != esquema
            or not lida.hostname
            or lida.username
            or lida.password
            or lida.query
            or lida.fragment
            or lida.path not in {"", "/"}
        ):
            raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)
    if not configuracao.base_dn or not configuracao.bind_dn:
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)
    if configuracao.filtro_conta.count("%s") != 1:
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)
    atributos = (
        configuracao.atributo_identificador,
        configuracao.atributo_nome,
        configuracao.atributo_email,
    )
    if not all(_NOME_LDAP.fullmatch(atributo) for atributo in atributos):
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)
    if not 0 < configuracao.timeout_conexao <= DEADLINE_SEGUNDOS:
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)
    if not 0 < configuracao.timeout_operacao <= DEADLINE_SEGUNDOS:
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)
    for arquivo in (configuracao.ca_arquivo, configuracao.bind_senha_arquivo):
        caminho = Path(arquivo)
        if not caminho.is_file() or caminho.stat().st_size == 0:
            raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)
    segredo = Path(configuracao.bind_senha_arquivo)
    # Secrets do Compose são somente leitura. No Docker Desktop o filesystem 9p ainda anuncia
    # modo 0777, embora recuse escrita; por isso a garantia combina bits e permissão efetiva.
    if os.name != "nt" and segredo.stat().st_mode & 0o022 and os.access(segredo, os.W_OK):
        raise _FalhaLDAP(CategoriaLDAP.CONFIGURACAO_RECUSADA)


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
            conexao.start_tls_s()
        return conexao
    except _FalhaLDAP:
        raise
    except Exception as erro:
        if isinstance(erro, getattr(ldap, "LDAPError", ())):
            raise _FalhaLDAP(_categoria_da_abertura(erro, ldap)) from erro
        raise


def _categoria_da_abertura(erro, ldap):
    """Separa a rede que não respondeu do TLS que recusou (achado A-184-01 da validação guiada).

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
            if not isinstance(erro, getattr(ldap, "LDAPError", ())):
                raise
            ultima = CategoriaLDAP.INDISPONIVEL
        finally:
            _fechar(conexao)
        logger.warning(
            # A mensagem não afirma a causa: quem a diz é o `code` (A-184-01).
            "Endpoint LDAP institucional falhou antes da prova da pessoa",
            extra={"operation": "gestao.entrada_ldap", "code": ultima.value, "endpoint": indice},
        )
    raise _FalhaLDAP(ultima)


def _valor_unico(atributos, nome):
    valores = atributos.get(nome) or atributos.get(nome.encode()) or []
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
        try:
            _configuracao()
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
                    raise _FalhaLDAP(CategoriaLDAP.INDISPONIVEL) from erro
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
            categoria = (
                CategoriaLDAP.CONFIGURACAO_RECUSADA
                if isinstance(erro, getattr(ldap, "INVALID_CREDENTIALS", ()))
                else CategoriaLDAP.INDISPONIVEL
            )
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
