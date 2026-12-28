"""Quem acompanha as inscrições de um Edital sem ser da gestão (233).

**Convida quem gere a comissão** (FR-13500): o papel que a constitui, ou a presidência deste
Processo. É a mesma pergunta da `015`, e não uma segunda regra.

**O acesso vence sozinho** (FR-13506): trinta dias depois do fim das inscrições. O fim é o da versão
vigente, de modo que a prorrogação estende o acesso, e ninguém precisa lembrar de retirá-lo.
"""

from datetime import timedelta

from django.db import IntegrityError, transaction

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.captacao.models import ConviteParaAcompanhar
from processo_seletivo.comissoes.domain.autorizacao import (
    BASES_DA_GESTAO_DA_COMISSAO,
    pode_gerir_comissao,
)
from processo_seletivo.comissoes.domain.funcoes import presidencias
from processo_seletivo.identidade.domain.enderecos import canonizar, endereco_aceitavel
from processo_seletivo.inscricoes.domain.periodo import (
    ENCERRADO,
    NAO_DESIGNADO,
    periodo_de_inscricoes,
)
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import cronogramas_vigentes
from processo_seletivo.seguranca.application.authorization import require_authorization_base
from processo_seletivo.shared.api.problems import DomainError

DEPOIS_DO_FIM = timedelta(days=30)
LIMITE_DO_NOME = 150


# --- Até quando se acompanha ----------------------------------------------------------------------


def fim_do_acesso(periodo):
    """O instante em que o acesso termina; `None` quando o Edital não diz o fim das inscrições."""
    return periodo.fim + DEPOIS_DO_FIM if periodo.fim else None


def ainda_se_acompanha(periodo, agora):
    if periodo.estado == NAO_DESIGNADO:
        return False
    if periodo.estado != ENCERRADO:
        return True
    fim = fim_do_acesso(periodo)
    return fim is not None and agora <= fim


def periodos(edital_ids, agora):
    """`{edital: Periodo}` dos publicados, em duas consultas."""
    publicados = list(
        Edital.objects.filter(pk__in=edital_ids, status=Edital.Status.PUBLICADO).values_list(
            "pk", flat=True
        )
    )
    # Sem a suspensão, e de propósito: suspenso ou aberto, acompanha-se igual, e ela não muda o fim.
    return {
        pk: periodo_de_inscricoes({"schedule": cronograma}, agora, suspensao=None)
        for pk, cronograma in cronogramas_vigentes(edital_ids=publicados, at=agora).items()
    }


def _que_se_acompanham(edital_ids, agora):
    ids = list(edital_ids)
    if not ids:
        return frozenset()
    return frozenset(pk for pk, p in periodos(ids, agora).items() if ainda_se_acompanha(p, agora))


def vigentes():
    return ConviteParaAcompanhar.objects.filter(retirado_em__isnull=True)


def editais_do_email(email_canonico, agora, *, confirmado_em=None):
    """Todos os que este e-mail acompanha, e não só o do convite pelo qual entrou (FR-13501).

    `confirmado_em` é quando o aparelho provou o e-mail. O Edital de que o acesso foi retirado
    depois disso pede outro código, ainda que o mesmo e-mail tenha sido convidado de novo: quem
    retira e reconvida quer justamente deixar de fora o aparelho que ficou com o código (FR-13505).
    """
    do_email = vigentes().filter(email_canonico=email_canonico)
    if confirmado_em is not None:
        do_email = do_email.exclude(
            edital_id__in=ConviteParaAcompanhar.objects.filter(
                email_canonico=email_canonico, retirado_em__gte=confirmado_em
            ).values("edital_id")
        )
    return _que_se_acompanham(do_email.values_list("edital_id", flat=True), agora)


def editais_que_preside(ator, agora):
    """Os dos Processos que a pessoa preside, na unidade em que está (FR-13507)."""
    if not getattr(ator, "subject", ""):
        return frozenset()
    processos = (
        presidencias()
        .filter(
            identity_subject=ator.subject,
            acesso_suspenso=False,
            processo__institution_scope=ator.institution_scope,
        )
        .values("processo_id")
    )
    return _que_se_acompanham(
        Edital.objects.filter(processo_id__in=processos).values_list("pk", flat=True), agora
    )


# --- Convidar e retirar ---------------------------------------------------------------------------


def nao_encontrado():
    return DomainError("not_found", "Recurso não encontrado.", 404)


def edital_de_quem_convida(ator, edital_id):
    """O Edital e a base que autoriza, ou a recusa: 404 fora da unidade, 403 dentro sem base."""
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise nao_encontrado()
    base = pode_gerir_comissao(ator, edital.processo)
    require_authorization_base(base is not None, bases=BASES_DA_GESTAO_DA_COMISSAO)
    return edital, base


def aceita_convite(edital, agora):
    return edital.pk in _que_se_acompanham([edital.pk], agora)


def _registrar(ator, base, edital, convite, operacao, agora, correlation_id):
    # O identificador, e não o nome nem o e-mail: a trilha não se apaga, e a linha já os guarda.
    record_event(
        actor=ator,
        permission=base.permissao,
        operation=operacao,
        aggregate=edital,
        now=agora,
        correlation_id=correlation_id,
        detalhe={"convite": str(convite.pk)},
    )


def convidar(*, ator, edital_id, nome, email, agora, correlation_id=""):
    """Grava o convite; quem chama envia a mensagem depois, fora da transação (FR-13503)."""
    edital, base = edital_de_quem_convida(ator, edital_id)
    if not aceita_convite(edital, agora):
        raise DomainError(
            "edital_sem_acompanhamento",
            "Só se convida para acompanhar um Edital publicado, até 30 dias depois do fim das "
            "inscrições.",
            409,
        )
    nome = " ".join((nome or "").split())
    if not nome or len(nome) > LIMITE_DO_NOME:
        raise DomainError("nome_invalido", "Informe o nome da pessoa, com até 150 letras.", 422)
    if not endereco_aceitavel(email or ""):
        raise DomainError("email_invalido", "Informe um e-mail válido.", 422)
    try:
        with transaction.atomic():
            convite = ConviteParaAcompanhar.objects.create(
                edital=edital,
                nome=nome,
                email_canonico=canonizar(email),
                convidado_por=ator.subject,
                convidado_em=agora,
            )
            _registrar(
                ator, base, edital, convite, "acompanhamento.convidar", agora, correlation_id
            )
    except IntegrityError as erro:
        raise DomainError(
            "convite_repetido", "Este e-mail já tem acesso a este Edital.", 409
        ) from erro
    return convite


def do_edital(edital, convite_id):
    convite = vigentes().filter(pk=convite_id, edital=edital).select_related("edital").first()
    if convite is None:
        raise nao_encontrado()
    return convite


def retirar(*, ator, edital_id, convite_id, agora, correlation_id=""):
    """Vale na consulta seguinte da tela aberta, em até dez segundos (FR-13505)."""
    edital, base = edital_de_quem_convida(ator, edital_id)
    convite = do_edital(edital, convite_id)
    with transaction.atomic():
        retirados = (
            vigentes().filter(pk=convite.pk).update(retirado_em=agora, retirado_por=ator.subject)
        )
        if retirados:
            _registrar(ator, base, edital, convite, "acompanhamento.retirar", agora, correlation_id)
    return convite
