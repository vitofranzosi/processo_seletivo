"""Quem vê a central de captação: a gestão, a TV e quem foi convidado (232, D-004; 233; 234).

**A pessoa entra pela gestão.** O login, os prazos da sessão e a unidade ativa são os de lá, e ela
vê só a unidade em que está (FR-13442). Quem preside um Processo vê os Editais dele, sem a permissão
e sem convite (233, FR-13507).

**O convidado prova o e-mail por um código**, e o aparelho o guarda por sete dias (233, FR-13504). O
cookie leva o identificador do convite e o instante do código, e nunca o e-mail; o acesso é
conferido no banco a cada consulta, e retirá-lo vale na hora.

**A TV é um aparelho, e não usa o login de ninguém.** Uma sessão aberta numa parede daria a gestão
inteira a quem passasse. A chave do link vira um cookie assinado, que vale só nesta página, e some
da barra de endereço (FR-13445). O cookie leva o resumo da chave, conferido no banco a cada
consulta: retirar o link ou gerar outro tira aquela TV, e só ela (234, FR-13608).
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from django.conf import settings
from django.urls import reverse

from processo_seletivo.captacao import convites, televisoes
from processo_seletivo.captacao.models import ConviteParaAcompanhar, Televisao
from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared.api.problems import DomainError

#: Escrita também, por extenso, em `interface/identidade.py`; `tests/captacao/test_acesso.py` prende
#: as duas pontas.
PERMISSAO = "captacao:consultar"

PARAMETRO = "chave"
COOKIE = "central_de_captacao"
SAL = "captacao.televisao"
UM_ANO = 365 * 24 * 60 * 60

COOKIE_DO_CONVITE = "acompanhamento_das_inscricoes"
SAL_DO_CONVITE = "captacao.convite"
VALIDADE_DO_CODIGO = timedelta(days=7)


@dataclass(frozen=True)
class Visitante:
    #: A unidade inteira: a quem tem a permissão, e à TV sem Editais escolhidos.
    unidade: str = ""
    #: Os Editais um a um: os do convite, os que a pessoa preside e os escolhidos para a TV.
    editais: frozenset = field(default_factory=frozenset)
    televisao: Televisao | None = None
    da_gestao: bool = False
    #: Se a central lhe oferece criar o link de uma TV (234, FR-13613).
    cria_link_de_tv: bool = False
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


def entra_pela_permissao(request):
    ator = identidade.ator_da_sessao(request)
    return ator is not None and ator.can(PERMISSAO)


def da_requisicao(request, agora):
    """O `Visitante`, ou `None` a quem nada alcança.

    **A pessoa antes do aparelho** (234, EC-8). O navegador que abriu um link de TV guarda o cookie
    dela por um ano, e quem depois entra ali por convite ou pela presidência não pode ficar preso ao
    que aquela TV mostra.
    """
    ator = identidade.ator_da_sessao(request)
    unidade = ator.institution_scope if entra_pela_permissao(request) else ""
    confirmacao = confirmacao_guardada(request)
    do_convite = confirmacao.editais(agora) if confirmacao else frozenset()
    editais = do_convite | convites.editais_que_preside(ator, agora)
    if unidade or editais:
        return Visitante(
            unidade=unidade,
            editais=editais,
            da_gestao=ator is not None,
            cria_link_de_tv=ator is not None and ator.can(televisoes.PERMISSAO),
            convidado=confirmacao.convite.nome if do_convite else "",
        )
    televisao = _televisao(request)
    if televisao is None:
        return None
    escolhidos = frozenset(televisao.editais.values_list("pk", flat=True))
    return Visitante(
        unidade="" if escolhidos else televisao.unidade, editais=escolhidos, televisao=televisao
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


def _televisao(request):
    return televisoes.pelo_resumo(
        request.get_signed_cookie(COOKIE, default="", salt=SAL, max_age=UM_ANO)
    )


def conferir_a_chave(informada):
    """A TV cujo link traz esta chave, ou a recusa."""
    televisao = televisoes.pelo_resumo(televisoes.resumir(informada))
    if televisao is None:
        raise DomainError(
            "chave_da_televisao_recusada",
            "Este link de TV não vale: foi retirado, trocado ou digitado errado. Peça outro ao "
            "Gestor da unidade.",
            403,
        )
    return televisao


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


def guardar(resposta, televisao):
    return _guardar(resposta, COOKIE, televisao.resumo, SAL)


def guardar_convite(resposta, convite, agora):
    """O cookie dura mais que os sete dias para a página saber a quem pedir outro código."""
    valor = f"{convite.pk}|{agora.isoformat()}"
    return _guardar(resposta, COOKIE_DO_CONVITE, valor, SAL_DO_CONVITE)


def esquecer_convite(resposta):
    resposta.delete_cookie(COOKIE_DO_CONVITE, path=reverse("interface:central-de-captacao"))
    return resposta
