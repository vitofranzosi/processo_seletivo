"""Aviso operacional da abertura do caso, sem dado de candidato (182, FR-8430, FR-8472).

A fila e ``Minhas atividades`` são a fonte do trabalho. O e-mail é apenas redundância operacional:
falhar não desfaz a inscrição, não altera prazo e não muda a atribuição do caso.
"""

import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives

from processo_seletivo.apoio.application import envios
from processo_seletivo.apoio.domain import nomes as dos_envios
from processo_seletivo.comissoes.domain.funcoes import quem_conduz
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.application.atendimento import contato_vigente
from processo_seletivo.seguranca.models import Vinculo
from processo_seletivo.shared import correio
from processo_seletivo.shared.application.commands import after_commit

logger = logging.getLogger("processo_seletivo.coincidencias")

# Declara à guarda de situações de mensagem que esta capacidade revisou a FR-084 da `010`.
REVISAO_DA_FR_084_PELA_182 = "2026-11-26"


def _emails_das_pessoas(subjects):
    if not subjects:
        return set()
    return {
        email.strip()
        for email in get_user_model()
        .objects.filter(username__in=subjects, is_active=True)
        .exclude(email="")
        .values_list("email", flat=True)
        if email.strip()
    }


def destinatarios(*, caso):
    """A presidência que conduz; sem ela, Gestores vigentes do escopo (182, FR-8460a).

    Sem a caixa institucional desde a `193` (FR-9550): ela vinha da regra do Edital, que saiu.
    """
    presidentes = set(
        quem_conduz()
        .filter(processo=caso.edital.processo)
        .values_list("identity_subject", flat=True)
    )
    if presidentes:
        emails = _emails_das_pessoas(presidentes)
    else:
        emails = set(
            Vinculo.objects.filter(
                escopo=caso.edital.processo.institution_scope,
                papel="gestor",
                revogacao__isnull=True,
                pessoa__is_active=True,
            )
            .exclude(pessoa__email="")
            .values_list("pessoa__email", flat=True)
        )
    return tuple(sorted(email for email in emails if email))


def _entregar(*, para, caso):
    edital = caso.edital
    mensagem = EmailMultiAlternatives(
        subject=f"Novo caso de CPF coincidente no Edital {edital.number}/{edital.year}",
        body=(
            f"Há um novo caso de CPF coincidente no Edital {edital.number}/{edital.year}.\n\n"
            "Acesse o GPS pela entrada habitual e abra Minhas atividades. "
            "Se o Processo estiver sem presidência ativa, ou com o acesso dela suspenso, o caso "
            "estará atribuído à Gestão.\n\n"
            "Esta mensagem não contém dados de candidato. A análise e a decisão devem ocorrer "
            "somente na área autenticada."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL or None,
        to=[para],
        reply_to=correio.responder_a(settings.DEFAULT_FROM_EMAIL, contato_vigente(edital.pk).email),
        headers=dict(correio.CABECALHOS),
    )
    envios.enviar(
        mensagem,
        tipo=dos_envios.CPF_COINCIDENTE_A_EQUIPE,
        # A inscrição diz de que Edital foi, para a página da pessoa no Apoio (239, FR-14124).
        inscricao_id=_uma_inscricao(caso),
        pessoa=_quem_e(para),
    )


def _uma_inscricao(caso):
    return (
        Inscricao.objects.filter(edital=caso.edital, cpf_normalizado=caso.cpf_normalizado)
        .order_by("-submitted_at", "id")
        .values_list("pk", flat=True)
        .first()
    )


def _quem_e(email):
    """O identificador de quem tem este e-mail, ou vazio. É por ele que o Apoio acha o envio."""
    return (
        get_user_model()
        .objects.filter(email=email, is_active=True)
        .order_by("username")
        .values_list("username", flat=True)
        .first()
        or ""
    )


def notificar(caso_id):
    """Entrega após o commit; uma falha técnica nunca volta à transação da inscrição."""
    from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente

    try:
        caso = CasoDeCpfCoincidente.objects.select_related("edital__processo").get(pk=caso_id)
        enderecos = destinatarios(caso=caso)
    except Exception:
        logger.exception(
            "Falha ao preparar aviso operacional de CPF coincidente.",
            extra={
                "code": "preparo_do_aviso_operacional_de_cpf_falhou",
                "operation": "coincidencias.notificar_abertura",
            },
        )
        return
    for endereco in enderecos:
        try:
            _entregar(para=endereco, caso=caso)
        except Exception:
            # Um endereço indisponível não cala os demais. O endereço não vai ao log: a equipe
            # precisa do código operacional, não de outra cópia de dado pessoal.
            logger.exception(
                "Falha ao enviar aviso operacional de CPF coincidente.",
                extra={
                    "code": "aviso_operacional_de_cpf_falhou",
                    "operation": "coincidencias.notificar_abertura",
                },
            )


def programar_abertura(*, caso):
    """Agenda uma vez, apenas quando o agregado acaba de nascer."""
    after_commit(lambda: notificar(caso.id))
