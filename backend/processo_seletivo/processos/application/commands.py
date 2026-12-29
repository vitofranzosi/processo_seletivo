from django.db import IntegrityError

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.editais.domain import contato as regra_do_contato
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import AtoAdministrativo, Edital, ProcessoSeletivo
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.concurrency import compare_and_swap
from processo_seletivo.shared.idempotency import finish as _finish_idempotency
from processo_seletivo.shared.idempotency import reserve
from processo_seletivo.unidades.application.selectors import exigir_unidade


def _contato(data):
    """As colunas do contato, ou a recusa: Edital não nasce sem e-mail (238, FR-14001)."""
    return regra_do_contato.colunas(
        regra_do_contato.conferir(
            data.get(regra_do_contato.EMAIL),
            data.get(regra_do_contato.TELEFONE),
            data.get(regra_do_contato.WHATSAPP),
        )
    )


def create_process_with_first_edital(*, actor, data, idempotency_key, correlation_id):
    require_permission(actor, "processo:criar")
    with command_context() as now:
        idem = reserve(actor=actor, operation="processo:criar", key=idempotency_key, payload=data)
        if idem.result_id:
            return ProcessoSeletivo.objects.get(pk=idem.result_id), idem.response_status
        # Processo novo só nasce em Unidade registrada e ativa (060, FR-1110). Sem ela, o primeiro
        # documento publicado não teria o que dizer no cabeçalho — e a recusa aqui é mais cedo e
        # mais clara do que lá.
        exigir_unidade(actor.institution_scope, ativa=True)
        # Antes do Processo: a recusa do contato não pode deixar meio caminho gravado.
        contato = _contato(data["firstEdital"])
        # Dois `create`, dois `except` (FR-022). Envolvê-los num bloco só devolvia sempre a
        # mensagem do Processo, inclusive quando o conflito era do Edital: `Edital` é único por
        # `(escopo, número, ano)` — não por Processo —, então repetir o número de qualquer outro
        # Edital do escopo fazia o sistema culpar a identificação institucional, que estava
        # correta. Quem recebia o erro corrigia o campo que não tinha problema.
        try:
            processo = ProcessoSeletivo.objects.create(
                institution_scope=actor.institution_scope,
                institutional_code=data["institutionalCode"],
                title=data["title"],
                created_at=now,
                created_by=actor.subject,
                last_changed_at=now,
            )
        except IntegrityError as exc:
            raise DomainError(
                "institutional_identifier_conflict",
                "Identificação institucional já utilizada.",
                409,
            ) from exc

        first = data["firstEdital"]
        try:
            Edital.objects.create(
                processo=processo,
                institution_scope=actor.institution_scope,
                number=first["number"],
                year=first["year"],
                title=first["title"],
                description=first.get("description", ""),
                **contato,
                created_at=now,
                created_by=actor.subject,
                last_edited_by=actor.subject,
            )
        except IntegrityError as exc:
            # O mesmo código que `create_edital` já devolve: nenhum erro novo é inventado.
            raise DomainError(
                "edital_identifier_conflict",
                f"Número/ano do Edital já utilizado: {first['number']}/{first['year']}.",
                409,
            ) from exc
        record_event(
            actor=actor,
            permission="processo:criar",
            operation="CRIAR",
            aggregate=processo,
            now=now,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
        )
        _finish_idempotency(idem, processo, 201)
        return processo, 201


def add_edital(*, actor, processo_id, data, idempotency_key, correlation_id):
    require_permission(actor, "edital:criar")
    with command_context() as now:
        try:
            # `select_for_update` porque o desfecho do Processo e a criação de um Edital nele
            # decidem coisas incompatíveis: sem o bloqueio, uma finalização concorrente encerra
            # o Processo entre a leitura do estado e o `INSERT`, e o Edital nasce depois do fim.
            processo = ProcessoSeletivo.objects.select_for_update().get(
                pk=processo_id, institution_scope=actor.institution_scope
            )
        except ProcessoSeletivo.DoesNotExist as exc:
            raise DomainError("not_found", "Recurso não encontrado.", 404) from exc
        idem = reserve(
            actor=actor, operation=f"edital:criar:{processo_id}", key=idempotency_key, payload=data
        )
        if idem.result_id:
            return Edital.objects.get(pk=idem.result_id), idem.response_status
        # Depois da repetição idempotente, como nos demais comandos: reenviar a requisição que já
        # criou o Edital continua devolvendo o mesmo Edital, mesmo com o Processo já encerrado.
        ensure_processo_accepts_changes(processo)
        # O Edital novo também, e pela mesma razão: o Processo de uma Unidade desativada termina o
        # que tem, mas não ganha Edital (060, FR-1110).
        exigir_unidade(actor.institution_scope, ativa=True)
        contato = _contato(data)
        try:
            edital = Edital.objects.create(
                processo=processo,
                institution_scope=actor.institution_scope,
                number=data["number"],
                year=data["year"],
                title=data["title"],
                description=data.get("description", ""),
                **contato,
                created_at=now,
                created_by=actor.subject,
                last_edited_by=actor.subject,
            )
        except IntegrityError as exc:
            raise DomainError(
                "edital_identifier_conflict", "Número/ano do Edital já utilizado.", 409
            ) from exc
        record_event(
            actor=actor,
            permission="edital:criar",
            operation="CRIAR",
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
        )
        _finish_idempotency(idem, edital, 201)
        return edital, 201


def activate_process(
    *, actor, processo_id, expected_revision, reason, idempotency_key, correlation_id
):
    require_permission(actor, "processo:ativar")
    with command_context() as now:
        try:
            processo = ProcessoSeletivo.objects.select_for_update().get(
                pk=processo_id, institution_scope=actor.institution_scope
            )
        except ProcessoSeletivo.DoesNotExist as exc:
            raise DomainError("not_found", "Recurso não encontrado.", 404) from exc
        idem = reserve(
            actor=actor,
            operation=f"processo:ativar:{processo_id}",
            key=idempotency_key,
            payload={"reason": reason},
        )
        if idem.result_id:
            return ProcessoSeletivo.objects.get(pk=idem.result_id), idem.response_status
        if processo.status != ProcessoSeletivo.Status.EM_ELABORACAO:
            raise DomainError(
                "invalid_state", "Somente Processo em elaboração pode ser ativado.", 409
            )
        previous_revision = processo.revision
        compare_and_swap(
            ProcessoSeletivo.objects,
            pk=processo.pk,
            expected_revision=expected_revision,
            status=ProcessoSeletivo.Status.ATIVO,
            last_changed_at=now,
        )
        processo.refresh_from_db()
        AtoAdministrativo.objects.create(
            aggregate_type="ProcessoSeletivo",
            aggregate_id=processo.pk,
            operation="ATIVAR",
            actor_subject=actor.subject,
            reason=reason,
            occurred_at=now,
        )
        record_event(
            actor=actor,
            permission="processo:ativar",
            operation="ATIVAR",
            aggregate=processo,
            now=now,
            correlation_id=correlation_id,
            reason=reason,
            previous_state=ProcessoSeletivo.Status.EM_ELABORACAO,
            previous_revision=previous_revision,
            idempotency_key=idempotency_key,
        )
        _finish_idempotency(idem, processo, 200)
        return processo, 200
