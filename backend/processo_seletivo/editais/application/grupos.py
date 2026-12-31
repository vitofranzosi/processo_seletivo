"""Declarar os grupos de prioridade do Edital em elaboração (204, FR-10800 a FR-10802).

**Comando próprio, e não `replace_draft`**, pela razão do teto, do Requerimento e da validade: os
grupos são do Edital, e aquele comando substitui o rascunho inteiro sem carregá-los. Por isso gravar
as outras etapas não os apaga.

A lista chega inteira e na ordem: a posição de cada grupo é o lugar dele na lista, e o comando a
reescreve contígua a cada gravação. A identidade é a que chegou — é ela que a inscrição guarda e que
a Retificação endereça depois de publicada.
"""

import uuid

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.editais.domain import grupos as regra
from processo_seletivo.editais.models import GrupoDePrioridade
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.concurrency import compare_and_swap

OPERACAO = "ALTERAR_GRUPOS_DE_PRIORIDADE"


def _recusa(detalhe, campo):
    return DomainError("grupos_invalidos", detalhe, 422, campo=campo)


def grupos_declarados(lista) -> list[dict]:
    """A lista conferida, com posição e nome normalizado — ou a recusa que nomeia o campo.

    A mesma conferência serve à composição, à cópia de outro Edital e à aplicação de um modelo: um
    conteúdo que a origem publicou sob regra mais frouxa recusa a cópia em vez de chegar ao
    rascunho.
    """
    declarados, nomes, identidades = [], {}, set()
    for posicao, item in enumerate(lista or [], start=1):
        nome = " ".join(str(item.get("name") or "").split())
        definicao = str(item.get("definition") or "").strip()
        if not nome:
            raise _recusa(f"Informe o nome do {posicao}º grupo.", f"grupo-{posicao}-nome")
        if len(nome) > regra.MAXIMO_DO_NOME:
            raise _recusa(
                f"O nome do {posicao}º grupo tem mais de {regra.MAXIMO_DO_NOME} caracteres. Deixe "
                "no nome só o que identifica o grupo, e o resto na definição.",
                f"grupo-{posicao}-nome",
            )
        if not definicao:
            raise _recusa(
                f"Informe a definição do grupo «{nome}»: é por ela que o candidato escolhe.",
                f"grupo-{posicao}-definicao",
            )
        normalizado = regra.normalizar_nome(nome)
        if normalizado in nomes:
            raise _recusa(
                f"O {posicao}º grupo repete o nome do {nomes[normalizado]}º, «{nome}». Cada grupo "
                "precisa de um nome próprio.",
                f"grupo-{posicao}-nome",
            )
        nomes[normalizado] = posicao
        try:
            identidade = uuid.UUID(str(item.get("id"))) if item.get("id") else uuid.uuid4()
        except ValueError as exc:
            raise _recusa(
                "A identificação de um dos grupos não é válida. Recarregue a página.", "grupos"
            ) from exc
        if identidade in identidades:
            raise _recusa(
                "Dois grupos chegaram com a mesma identificação. Recarregue a página.", "grupos"
            )
        identidades.add(identidade)
        declarados.append(
            {
                "id": identidade,
                "posicao": posicao,
                "nome": nome,
                "nome_normalizado": normalizado,
                "definicao": definicao,
            }
        )
    if 0 < len(declarados) < regra.MINIMO:
        raise _recusa(
            "Com um grupo só não há prioridade a ordenar. Acrescente o segundo grupo, ou retire "
            "este.",
            "grupos",
        )
    return declarados


def gravar_grupos(edital, declarados):
    """Troca os grupos do rascunho, sem transação, revisão nem trilha próprias.

    É o que a cópia de outro Edital chama dentro da operação dela, que já tem uma revisão e um
    registro. Apaga e recria com a identidade recebida, como `replace_draft` faz com o resto do
    rascunho: a unicidade da posição recusaria a troca de duas linhas no lugar.
    """
    alheios = GrupoDePrioridade.objects.filter(pk__in=[g["id"] for g in declarados]).exclude(
        edital=edital
    )
    if alheios.exists():
        raise _recusa(
            "Um dos grupos enviados pertence a outro Edital. Recarregue a página.", "grupos"
        )
    GrupoDePrioridade.objects.filter(edital=edital).delete()
    GrupoDePrioridade.objects.bulk_create(
        [GrupoDePrioridade(edital=edital, **grupo) for grupo in declarados]
    )


def atualizar_grupos(*, actor, edital_id, expected_revision, grupos, correlation_id=""):
    """Grava a lista ordenada. **A mesma lista não grava nem audita**, como o município.

    A etapa Classificação chama este comando a cada gravação, e um registro por gravação encheria a
    trilha de atos que não aconteceram.
    """
    require_permission(actor, "edital:elaborar", edital_id=edital_id)
    declarados = grupos_declarados(grupos)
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
                "Os grupos de prioridade só podem mudar com o Edital em elaboração.",
                409,
            )
        if edital.revision != expected_revision:
            raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)
        atuais = [
            (grupo.pk, grupo.posicao, grupo.nome, grupo.definicao)
            for grupo in edital.grupos_de_prioridade.all()
        ]
        if atuais == [(g["id"], g["posicao"], g["nome"], g["definicao"]) for g in declarados]:
            return edital
        gravar_grupos(edital, declarados)
        compare_and_swap(
            Edital.objects,
            pk=edital.pk,
            expected_revision=expected_revision,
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
                "grupos: " + "; ".join(grupo["nome"] for grupo in declarados)
                if declarados
                else "sem grupos de prioridade"
            ),
        )
        return edital
