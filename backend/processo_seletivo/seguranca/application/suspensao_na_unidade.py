"""Suspender e reverter uma pessoa numa unidade só (249, FR-15207 a FR-15212).

- **Prevalece sobre papel e comissão, e só naquela unidade.** Quem lê é `acessos.acesso_da_pessoa`,
  a cada ação: a sessão continua aberta, e nela a unidade deixa de existir para a pessoa.
- **Não revoga nada.** A reversão devolve o que ainda estiver vigente.
- **Quem suspende** é quem gere os acessos da unidade. Nunca a si mesmo; e quem também os gere só o
  nível institucional alcança, pela mesma razão por que só ele lhe concede o papel (106, `D-005`).

A institucional continua em `suspensao.py`, com o efeito e a autoridade dela.
"""

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.seguranca.acessos import ADMINISTRADOR_DE_ACESSOS, GERIR
from processo_seletivo.seguranca.application import acessos
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.seguranca.models import (
    ReversaoDeSuspensaoNaUnidade,
    SuspensaoNaUnidade,
)
from processo_seletivo.shared.api.problems import DomainError

PROPRIA_SUSPENSAO = "propria_suspensao"
SO_PELO_NIVEL_INSTITUCIONAL = "suspensao_so_institucional"
JA_SUSPENSA = "pessoa_ja_suspensa_na_unidade"
NAO_SUSPENSA = "pessoa_nao_suspensa_na_unidade"


def aberta(pessoa_id, escopo):
    return (
        SuspensaoNaUnidade.objects.filter(pessoa_id=pessoa_id, escopo=escopo, reversao__isnull=True)
        .order_by("-suspensa_em")
        .first()
    )


def _autoridade(ator, pessoa):
    escopo = ator.institution_scope if ator is not None else ""
    require_permission(ator, GERIR, institution_scope=escopo)
    if pessoa.username == ator.subject:
        raise DomainError(
            PROPRIA_SUSPENSAO,
            "Ninguém suspende nem reverte a própria suspensão. Peça a outra pessoa com a mesma "
            "permissão.",
            403,
        )
    if (
        acessos.vigentes()
        .filter(pessoa=pessoa, escopo=escopo, papel=ADMINISTRADOR_DE_ACESSOS)
        .exists()
    ):
        raise DomainError(
            SO_PELO_NIVEL_INSTITUCIONAL,
            "Esta pessoa administra os acessos da unidade. Quem a suspende, ou lhe revoga o papel, "
            "é a administração institucional.",
            403,
        )
    return escopo


def conferir_suspensao(ator, *, pessoa):
    escopo = _autoridade(ator, pessoa)
    if aberta(pessoa.pk, escopo) is not None:
        raise DomainError(JA_SUSPENSA, "Esta pessoa já está suspensa nesta unidade.", 409)


def conferir_reversao(ator, *, pessoa):
    escopo = _autoridade(ator, pessoa)
    if aberta(pessoa.pk, escopo) is None:
        raise DomainError(NAO_SUSPENSA, "Esta pessoa não está suspensa nesta unidade.", 409)


def suspender(ator, *, pessoa, motivo, now, correlation_id=""):
    _autoridade(ator, pessoa)
    motivo = acessos._exigir_motivo(motivo)
    with transaction.atomic():
        # A pessoa trancada serializa duas suspensões, e a concessão que tranca a mesma linha.
        get_user_model().objects.select_for_update().filter(pk=pessoa.pk).first()
        escopo = _autoridade(ator, pessoa)
        if aberta(pessoa.pk, escopo) is not None:
            raise DomainError(JA_SUSPENSA, "Esta pessoa já está suspensa nesta unidade.", 409)
        suspensao = SuspensaoNaUnidade.objects.create(
            pessoa=pessoa, escopo=escopo, suspensa_em=now, suspensa_por=ator.subject, motivo=motivo
        )
        _registrar(ator, "ACESSO_SUSPENDER", suspensao, now, correlation_id, motivo)
    return suspensao


def reverter(ator, *, pessoa, motivo, now, correlation_id=""):
    _autoridade(ator, pessoa)
    motivo = acessos._exigir_motivo(motivo)
    nao_suspensa = DomainError(NAO_SUSPENSA, "Esta pessoa não está suspensa nesta unidade.", 409)
    with transaction.atomic():
        get_user_model().objects.select_for_update().filter(pk=pessoa.pk).first()
        escopo = _autoridade(ator, pessoa)
        suspensao = aberta(pessoa.pk, escopo)
        if suspensao is None:
            raise nao_suspensa
        try:
            with transaction.atomic():
                reversao = ReversaoDeSuspensaoNaUnidade.objects.create(
                    suspensao=suspensao, revertida_em=now, revertida_por=ator.subject, motivo=motivo
                )
        except IntegrityError as erro:
            raise nao_suspensa from erro
        _registrar(ator, "ACESSO_REVERTER_SUSPENSAO", suspensao, now, correlation_id, motivo)
    return reversao


def _registrar(ator, operacao, suspensao, now, correlation_id, motivo):
    record_event(
        actor=ator,
        permission=GERIR,
        operation=operacao,
        aggregate=suspensao,
        now=now,
        correlation_id=correlation_id,
        reason=motivo,
        new_state="suspensa" if operacao == "ACESSO_SUSPENDER" else "ativa",
        new_revision=None,
        detalhe={"pessoa": suspensao.pessoa.username, "unidade": suspensao.escopo},
    )
