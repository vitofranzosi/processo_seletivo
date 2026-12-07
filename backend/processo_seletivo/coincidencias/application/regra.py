"""Declara a regra de CPF coincidente no Edital ainda em elaboração (182, FR-8400 a FR-8405).

O objeto vive fora do rascunho substituído porque referencia Eventos persistidos. A composição
o grava por comando próprio, sob a mesma revisão otimista do Edital; publicado, a autoridade passa
a ser o snapshot e qualquer correção dos dois textos segue por Retificação.
"""

from uuid import UUID

from django.core.exceptions import ValidationError

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.coincidencias.models import RegraDeCpfCoincidente
from processo_seletivo.editais.models import EventoCronograma
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.concurrency import compare_and_swap

OPERACAO = "ALTERAR_REGRA_DE_CPF_COINCIDENTE"


def _identificador(valor, campo):
    try:
        return UUID(str(valor))
    except (ValueError, TypeError, AttributeError) as exc:
        raise DomainError(
            "field_constraint_violated",
            "Escolha um Evento do Cronograma deste Edital.",
            422,
            campo=campo,
        ) from exc


def _prazo(valor):
    try:
        prazo = int(str(valor))
    except (ValueError, TypeError) as exc:
        raise DomainError(
            "field_constraint_violated",
            "O prazo de guarda deve ser um número inteiro positivo.",
            422,
            campo="cpf-retencao-dias",
        ) from exc
    if prazo < 1:
        raise DomainError(
            "field_constraint_violated",
            "O prazo de guarda deve ser maior que zero.",
            422,
            campo="cpf-retencao-dias",
        )
    return prazo


def _evento(edital, valor, campo):
    identidade = _identificador(valor, campo)
    try:
        return EventoCronograma.objects.get(id=identidade, cronograma__edital=edital)
    except (EventoCronograma.DoesNotExist, ValidationError) as exc:
        raise DomainError(
            "field_constraint_violated",
            "Escolha um Evento do Cronograma deste Edital.",
            422,
            campo=campo,
        ) from exc


def atualizar_regra(
    *,
    actor,
    edital_id,
    expected_revision,
    ativa,
    evento_de_evidencia_id="",
    evento_de_revisao_id="",
    email_institucional="",
    instrucoes="",
    prazo_de_guarda_dias="",
    correlation_id="",
):
    """Cria, altera ou retira a regra do rascunho sem tocar nas coleções do Edital."""
    require_permission(actor, "edital:elaborar")
    with command_context() as now:
        try:
            edital = (
                Edital.objects.select_for_update()
                .select_related("processo")
                .get(pk=edital_id, institution_scope=actor.institution_scope)
            )
        except Edital.DoesNotExist as exc:
            raise DomainError("not_found", "Recurso não encontrado.", 404) from exc
        ensure_processo_accepts_changes(edital.processo)
        if edital.status != Edital.Status.EM_ELABORACAO:
            raise DomainError(
                "invalid_state",
                "Somente a regra de Edital em elaboração pode ser alterada.",
                409,
            )
        if edital.revision != expected_revision:
            raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)

        atual = RegraDeCpfCoincidente.objects.filter(edital=edital).first()
        if not ativa:
            if atual is None:
                return edital
            compare_and_swap(
                Edital.objects,
                pk=edital.pk,
                expected_revision=expected_revision,
                last_edited_by=actor.subject,
            )
            atual.delete()
            razao = "regra de CPF coincidente não declarada"
        else:
            evidencia = _evento(edital, evento_de_evidencia_id, "cpf-evento-evidencia")
            revisao = _evento(edital, evento_de_revisao_id, "cpf-evento-revisao")
            if evidencia.id == revisao.id:
                raise DomainError(
                    "field_constraint_violated",
                    "Evidência e revisão precisam usar Eventos distintos.",
                    422,
                    campo="cpf-evento-revisao",
                )
            email = (email_institucional or "").strip()
            if not email or "@" not in email:
                raise DomainError(
                    "field_constraint_violated",
                    "Informe o e-mail institucional que receberá as manifestações.",
                    422,
                    campo="cpf-email-institucional",
                )
            texto = (instrucoes or "").strip()
            if not texto:
                raise DomainError(
                    "field_constraint_violated",
                    "Informe as orientações que o candidato receberá.",
                    422,
                    campo="cpf-instrucoes",
                )
            prazo = _prazo(prazo_de_guarda_dias)
            valores = {
                "evento_de_evidencia": evidencia,
                "evento_de_revisao": revisao,
                "email_institucional": email,
                "instrucoes": texto,
                "prazo_de_guarda_dias": prazo,
            }
            if atual is not None and all(
                getattr(atual, chave) == valor for chave, valor in valores.items()
            ):
                return edital
            compare_and_swap(
                Edital.objects,
                pk=edital.pk,
                expected_revision=expected_revision,
                last_edited_by=actor.subject,
            )
            RegraDeCpfCoincidente.objects.update_or_create(edital=edital, defaults=valores)
            razao = "regra de CPF coincidente declarada"

        edital.refresh_from_db()
        record_event(
            actor=actor,
            permission="edital:elaborar",
            operation=OPERACAO,
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            previous_state=edital.status,
            previous_revision=expected_revision,
            reason=razao,
        )
        return edital
