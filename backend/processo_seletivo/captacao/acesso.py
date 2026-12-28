"""Quem vê a central de captação: a gestão, a televisão e quem foi convidado (232, D-004; 233).

**A pessoa entra pela gestão.** O login, os prazos da sessão e a unidade ativa são os de lá, e ela
vê só a unidade em que está (FR-13442). Quem preside um Processo vê os Editais dele, sem a permissão
e sem convite (233, FR-13507).

**O convidado prova o e-mail por um código**, e o aparelho o guarda por sete dias (233, FR-13504). O
cookie leva o identificador do convite e o instante do código, e nunca o e-mail; o acesso é
conferido no banco a cada consulta, e retirá-lo vale na hora.

**A televisão não usa o login de ninguém.** Uma sessão aberta num corredor daria a gestão inteira a
quem passasse. A chave do endereço vira um cookie assinado, que vale só nesta página, e some da
barra de endereço (FR-13445). O cookie leva o resumo da chave: trocá-la tira as televisões que usam
a antiga (FR-13444).

**A chave vem de um arquivo, e nunca do repositório nem do log**, como o segredo da `210`. Lida a
cada consulta: trocá-la não pede reinício.
"""

import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.urls import reverse
from django.utils.crypto import constant_time_compare

from processo_seletivo.captacao import convites
from processo_seletivo.captacao.models import ConviteParaAcompanhar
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

COOKIE_DO_CONVITE = "acompanhamento_das_inscricoes"
SAL_DO_CONVITE = "captacao.convite"
VALIDADE_DO_CODIGO = timedelta(days=7)


@dataclass(frozen=True)
class Visitante:
    #: A unidade inteira, a quem tem a permissão.
    unidade: str = ""
    #: Os Editais um a um: os do convite e os que a pessoa preside.
    editais: frozenset = field(default_factory=frozenset)
    #: A televisão vê todos, e escolhe a unidade no endereço.
    televisao: bool = False
    da_gestao: bool = False
    #: O nome de quem entrou por convite, que a tela mostra.
    convidado: str = ""


@dataclass(frozen=True)
class Confirmacao:
    """O que o cookie do convite diz deste aparelho."""

    convite: ConviteParaAcompanhar
    em: datetime

    def vale(self, agora):
        return agora - self.em < VALIDADE_DO_CODIGO

    def editais(self, agora):
        if not self.vale(agora):
            return frozenset()
        return convites.editais_do_email(self.convite.email_canonico, agora, confirmado_em=self.em)


def da_requisicao(request, agora):
    """O `Visitante`, ou `None` a quem nada alcança."""
    ator = identidade.ator_da_sessao(request)
    unidade = ator.institution_scope if ator is not None and ator.can(PERMISSAO) else ""
    if not unidade and _cookie_vale(request):
        return Visitante(televisao=True)
    confirmacao = confirmacao_guardada(request)
    do_convite = confirmacao.editais(agora) if confirmacao else frozenset()
    editais = do_convite | convites.editais_que_preside(ator, agora)
    if not (unidade or editais):
        return None
    return Visitante(
        unidade=unidade,
        editais=editais,
        da_gestao=ator is not None,
        convidado=confirmacao.convite.nome if do_convite else "",
    )


def recusar(request):
    """A resposta a quem nada alcança: pedir o que falta, ou dizer de quem é a permissão."""
    if identidade.ator_da_sessao(request) is None:
        return identidade.pedir_identificacao(request)
    require_authorization_base(False, bases=[base_de_permissao("acompanhar a central de captação")])


def confirmacao_guardada(request):
    """A `Confirmacao` deste aparelho, ainda que os sete dias tenham passado, ou `None`."""
    guardado = request.get_signed_cookie(COOKIE_DO_CONVITE, default="", salt=SAL_DO_CONVITE)
    convite_id, _, em = guardado.partition("|")
    if not em:
        return None
    convite = ConviteParaAcompanhar.objects.filter(pk=convite_id).first()
    return Confirmacao(convite, datetime.fromisoformat(em)) if convite else None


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


def _guardar(resposta, nome, valor, sal):
    resposta.set_signed_cookie(
        nome,
        valor,
        salt=sal,
        max_age=UM_ANO,
        path=reverse("interface:central-de-captacao"),
        secure=settings.SESSION_COOKIE_SECURE,
        httponly=True,
        samesite="Lax",
    )
    return resposta


def guardar(resposta, resumo):
    return _guardar(resposta, COOKIE, resumo, SAL)


def guardar_convite(resposta, convite, agora):
    """O cookie dura mais que os sete dias para a página saber a quem pedir outro código."""
    valor = f"{convite.pk}|{agora.isoformat()}"
    return _guardar(resposta, COOKIE_DO_CONVITE, valor, SAL_DO_CONVITE)


def esquecer_convite(resposta):
    resposta.delete_cookie(COOKIE_DO_CONVITE, path=reverse("interface:central-de-captacao"))
    return resposta
