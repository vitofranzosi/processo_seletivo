"""Declarar, no Edital em elaboração, se ele pergunta onde o candidato mora (205, FR-10903).

**Comando próprio, e não `replace_draft`**, pela razão do teto e do Requerimento de Matrícula: é
coluna de **raiz** do Edital, e aquele comando substitui o rascunho inteiro sem carregá-la. Por isso
gravar as outras etapas não muda a escolha (FR-10904).

**Não se retifica** (D-007). Ligar ou desligar a pergunta no meio do prazo deixaria parte dos
inscritos com a resposta e parte sem, e a distribuição não descreveria ninguém.
"""

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.concurrency import compare_and_swap

OPERACAO = "ALTERAR_MUNICIPIO_DO_CANDIDATO"


def atualizar_municipio_do_candidato(
    *, actor, edital_id, expected_revision, solicita, correlation_id=""
):
    """Grava a escolha. **Sem chave de idempotência**, como o teto: isto edita rascunho.

    **O mesmo valor não grava nem audita.** A etapa Inscrição chama este comando a cada gravação, e
    um registro por gravação encheria a trilha de atos que não aconteceram.
    """
    require_permission(actor, "edital:elaborar", edital_id=edital_id)
    if not isinstance(solicita, bool):
        raise DomainError(
            "invalid_payload",
            "Escolha se o Edital solicita o município e o estado de residência do candidato.",
            422,
            campo="solicita_municipio",
        )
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
                "A pergunta sobre o município só pode mudar com o Edital em elaboração.",
                409,
            )
        if edital.revision != expected_revision:
            raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)
        if edital.solicita_municipio == solicita:
            return edital
        compare_and_swap(
            Edital.objects,
            pk=edital.pk,
            expected_revision=expected_revision,
            solicita_municipio=solicita,
            last_edited_by=actor.subject,
        )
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
            reason=(
                "solicita município e estado" if solicita else "não solicita município e estado"
            ),
        )
        return edital
