"""Declarar, no Edital em elaboração, a regra de validade do processo seletivo (187, FR-8900).

**Comando próprio, e não `replace_draft`**, pela razão do teto e do Requerimento de Matrícula: a
regra é coluna de **raiz** do Edital, e aquele comando substitui o rascunho sem carregá-la. A etapa
Conteúdo chama este comando antes de gravar as seções, e gravar as outras etapas não a apaga.

**A regra mora no comando, e não só no formulário** (T-002): a forma é conferida aqui, com o campo
que falta, e de novo na publicação, para o que chegar por outro canal.

**Nenhum fato de execução nasce aqui.** O início e as prorrogações são registros da divulgação,
depois da publicação; este comando declara a norma, e só ela.
"""

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.editais.domain import validade as regra_da_validade
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.concurrency import compare_and_swap

OPERACAO = "ALTERAR_VALIDADE_DO_PROCESSO_SELETIVO"


def _descrever(regra):
    if regra is None:
        return "não estruturada"
    duracao = regra["duration"]
    return (
        f"{duracao['amount']} {regra_da_validade.ROTULO_DA_UNIDADE[duracao['unit']]}, "
        f"{regra['anchor']}, prorrogação {regra['extension']}"
    )


def atualizar_validade(*, actor, edital_id, expected_revision, regra, correlation_id=""):
    """Grava a regra, ou `None` para "não estruturada". **Sem chave de idempotência**, como o teto.

    Edita rascunho, e não pratica ato irreversível: repetir escreve o mesmo valor, e o mesmo valor
    não grava nem audita — a etapa Conteúdo chama este comando a cada gravação, também quando só o
    texto de uma seção mudou.
    """
    require_permission(actor, "edital:elaborar", edital_id=edital_id)
    regra = regra_da_validade.normalizada(regra) if regra is not None else None
    achados = regra_da_validade.problemas(regra)
    if achados:
        campo, frase = achados[0]
        raise DomainError("validade_invalida", frase, 422, campo=campo)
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
            # Publicado não se edita; retifica-se — e a Retificação confere o que já aconteceu
            # (D-009).
            raise DomainError(
                "invalid_state",
                "Somente a validade de Edital em elaboração pode ser alterada.",
                409,
            )
        if edital.revision != expected_revision:
            raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)
        if edital.validade == regra:
            return edital
        compare_and_swap(
            Edital.objects,
            pk=edital.pk,
            expected_revision=expected_revision,
            validade=regra,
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
            reason=_descrever(regra),
        )
        return edital
