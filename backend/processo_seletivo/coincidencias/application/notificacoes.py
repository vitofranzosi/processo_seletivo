"""Aviso operacional da abertura do caso, sem dado de candidato (182, FR-8430, FR-8472).

A fila e ``Minhas atividades`` são a fonte do trabalho. O e-mail é apenas redundância operacional:
falhar não desfaz a inscrição, não altera prazo e não muda a atribuição do caso.
"""

import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives

from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.publicacoes.models import VersaoConsolidada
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


def destinatarios(*, caso, email_institucional):
    """Presidência ativa; sem ela, Gestores vigentes do escopo; sempre a caixa publicada."""
    presidentes = set(
        MembroComissao.objects.filter(
            processo=caso.edital.processo,
            ativo=True,
            funcao=Funcao.PRESIDENTE,
        ).values_list("identity_subject", flat=True)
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
    if email_institucional:
        emails.add(email_institucional.strip())
    return tuple(sorted(email for email in emails if email))


def _entregar(*, para, caso):
    edital = caso.edital
    mensagem = EmailMultiAlternatives(
        subject=f"Novo caso de CPF coincidente no Edital {edital.number}/{edital.year}",
        body=(
            f"Há um novo caso de CPF coincidente no Edital {edital.number}/{edital.year}.\n\n"
            "Acesse o GPS pela entrada habitual e abra Minhas atividades. "
            "Se o Processo ainda não tiver presidência ativa, o caso estará atribuído à Gestão.\n\n"
            "Esta mensagem não contém dados de candidato. A análise e a decisão devem ocorrer "
            "somente na área autenticada."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL or None,
        to=[para],
        headers=dict(correio.CABECALHOS),
    )
    mensagem.send(fail_silently=False)


def notificar(caso_id, versao_id):
    """Entrega após o commit; uma falha técnica nunca volta à transação da inscrição."""
    from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente

    try:
        caso = CasoDeCpfCoincidente.objects.select_related("edital__processo").get(pk=caso_id)
        versao = VersaoConsolidada.objects.only("content").get(pk=versao_id)
        regra = versao.content.get("coincidentCpfRule") or {}
        enderecos = destinatarios(
            caso=caso, email_institucional=regra.get("institutionalEmail", "")
        )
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


def programar_abertura(*, caso, versao):
    """Agenda uma vez, apenas quando o agregado acaba de nascer."""
    after_commit(lambda: notificar(caso.id, versao.id))
