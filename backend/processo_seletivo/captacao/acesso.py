"""Quem vê a central de captação: a pessoa, pela permissão, e a televisão, pela chave (232, D-004).

**A pessoa entra pela gestão.** O login, os prazos da sessão e a unidade ativa são os de lá, e ela
vê só a unidade em que está (FR-13442).

**A televisão não usa o login de ninguém.** Uma sessão aberta num corredor daria a gestão inteira a
quem passasse. A chave do endereço vira um cookie assinado, que vale só nesta página, e some da
barra de endereço (FR-13445). O cookie leva o resumo da chave: trocá-la tira as televisões que usam
a antiga (FR-13444).

**A chave vem de um arquivo, e nunca do repositório nem do log**, como o segredo da `210`. Lida a
cada consulta: trocá-la não pede reinício.
"""

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings
from django.urls import reverse
from django.utils.crypto import constant_time_compare

from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared.api.problems import DomainError

logger = logging.getLogger("processo_seletivo.captacao")

#: Escrita também, por extenso, em `interface/identidade.py`; `tests/captacao/test_acesso.py` prende
#: as duas pontas.
PERMISSAO = "captacao:consultar"

PARAMETRO = "chave"
COOKIE = "central_de_captacao"
SAL = "captacao.televisao"
UM_ANO = 365 * 24 * 60 * 60
TAMANHO_MINIMO_DA_CHAVE = 32


@dataclass(frozen=True)
class Visitante:
    #: A unidade da pessoa; vazia na televisão, que a escolhe no endereço.
    unidade: str = ""
    da_gestao: bool = False


def da_requisicao(request):
    """O `Visitante`, ou `None` a quem não se identificou; a pessoa sem a permissão é recusada."""
    ator = identidade.ator_da_sessao(request)
    if ator is not None and ator.can(PERMISSAO):
        return Visitante(unidade=ator.institution_scope, da_gestao=True)
    if _cookie_vale(request):
        return Visitante()
    if ator is not None:
        require_authorization_base(
            False, bases=[base_de_permissao("acompanhar a central de captação")]
        )
    return None


def _chave():
    """A chave da televisão, ou vazio quando nenhuma televisão entra."""
    caminho = settings.CENTRAL_DE_CAPTACAO_CHAVE_ARQUIVO
    if not caminho:
        return ""
    try:
        chave = Path(caminho).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError) as erro:
        logger.error("central_de_captacao_chave_ilegivel: %s", type(erro).__name__)
        return ""
    if len(chave) < TAMANHO_MINIMO_DA_CHAVE:
        logger.error("central_de_captacao_chave_curta")
        return ""
    return chave


def _resumo(chave):
    return hashlib.sha256(chave.encode()).hexdigest()


def _cookie_vale(request):
    guardado = request.get_signed_cookie(COOKIE, default="", salt=SAL, max_age=UM_ANO)
    chave = _chave() if guardado else ""
    return bool(chave) and constant_time_compare(guardado, _resumo(chave))


def conferir_a_chave(informada):
    """O que o cookie guarda, quando a chave do endereço confere; senão, a recusa."""
    chave = _chave()
    if not chave or not constant_time_compare(informada, chave):
        raise DomainError(
            "chave_da_televisao_recusada",
            "A chave deste endereço não vale. Peça o endereço atual a quem cuida das televisões.",
            403,
        )
    return _resumo(chave)


def guardar(resposta, resumo):
    resposta.set_signed_cookie(
        COOKIE,
        resumo,
        salt=SAL,
        max_age=UM_ANO,
        path=reverse("interface:central-de-captacao"),
        secure=settings.SESSION_COOKIE_SECURE,
        httponly=True,
        samesite="Lax",
    )
    return resposta
