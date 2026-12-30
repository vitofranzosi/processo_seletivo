"""Uma pessoa assume as atribuições de outra, com as avaliações pendentes (250, FR-15314, FR-15315).

Numa transação, e com os comandos que já existem: incluir, alocar, retirar as Atribuições pendentes,
distribuí-las a quem assume, e só então tirar a alocação de quem sai. **Quem decide cada avaliação é
a distribuição**: impedimento, exposição a parecer (165) e conflito de agenda (179) recusam ali, e o
que ela recusar fica sem avaliador, dito no resultado. Ninguém recebe por cima de uma regra, e a
concluída não é tocada — a retirada nem a alcança.
"""

from django.db import transaction

from processo_seletivo.avaliacoes.application import distribuicao
from processo_seletivo.avaliacoes.models import Atribuicao, Avaliacao
from processo_seletivo.comissoes.application import alocacao, comissao
from processo_seletivo.comissoes.application.equipe import (
    chave_do_passo,
    membros_por_subject,
    passar_presidencia,
)
from processo_seletivo.comissoes.models import (
    AlocacaoAConferencia,
    AlocacaoEtapa,
    Funcao,
    MembroComissao,
)
from processo_seletivo.shared.api.problems import DomainError


def _pendentes(membro, edital_id, etapa_id):
    return list(
        Atribuicao.objects.filter(membro=membro, edital_id=edital_id, etapa_id=etapa_id, ativo=True)
        .exclude(avaliacao__estado=Avaliacao.Estado.CONCLUIDA)
        .order_by("inscricao__protocolo", "id")
        .values_list("id", "inscricao_id")
    )


def substituir(
    *,
    actor,
    processo_id,
    sai_id,
    entra,
    alocacoes,
    conferencias=(),
    presidencia=False,
    deixa_a_comissao=True,
    idempotency_key,
    correlation_id,
):
    """`entra` é `(subject, rótulo)`; `alocacoes` e `conferencias`, os ids das que passam.

    Devolve `{"passaram": n, "sem_avaliador": n, "motivos": [...]}`.
    """
    comum = {"actor": actor, "processo_id": processo_id, "correlation_id": correlation_id}

    def chave(passo):
        return chave_do_passo(idempotency_key, passo)

    with transaction.atomic():
        sai = MembroComissao.objects.filter(
            pk=comissao.identificador(sai_id), processo_id=processo_id, ativo=True
        ).first()
        if sai is None:
            raise comissao.nao_encontrado()
        subject, rotulo = entra
        if subject == sai.identity_subject:
            raise DomainError("mesma_pessoa", "Escolha outra pessoa para assumir.", 422)
        comissao.adicionar_varios(
            **comum, entradas=[(subject, rotulo)], funcao=Funcao.MEMBRO, idempotency_key=chave("e")
        )
        assume = membros_por_subject(processo_id, [subject])[subject]
        if presidencia and sai.funcao == Funcao.PRESIDENTE:
            passar_presidencia(**comum, membro_id=assume.id, idempotency_key=chave("presidencia"))
        elif deixa_a_comissao and sai.funcao == Funcao.PRESIDENTE:
            # A recusa de sempre, antes de mover trabalho: a comissão não fica sem presidente.
            comissao._exigir_presidencia_apos(
                sai.processo, sai, nova_funcao=None, alocacoes_sobrevivem=False
            )
        passaram, motivos, sem_avaliador = 0, [], 0
        etapas = list(
            AlocacaoEtapa.objects.filter(
                pk__in=[comissao.identificador(i) for i in alocacoes], membro=sai, ativo=True
            ).order_by("edital_id", "etapa_id")
        )
        for item in etapas:
            par = f"{item.edital_id}:{item.etapa_id}"
            alocacao.alocar_varios(
                **comum,
                membro_ids=[assume.id],
                edital_id=item.edital_id,
                etapa_id=item.etapa_id,
                idempotency_key=chave(f"aloca:{par}"),
            )
            pendentes = _pendentes(sai, item.edital_id, item.etapa_id)
            if pendentes:
                distribuicao.remover_atribuicao(
                    **comum,
                    atribuicao_ids=[a for a, _ in pendentes],
                    idempotency_key=chave(f"retira:{par}"),
                )
                resultado = distribuicao.distribuir(
                    **comum,
                    edital_id=item.edital_id,
                    etapa_id=item.etapa_id,
                    membro_ids=[assume.id],
                    inscricao_ids=[i for _, i in pendentes],
                    idempotency_key=chave(f"distribui:{par}"),
                )
                passaram += resultado["feitas"]
                sem_avaliador += len(pendentes) - resultado["feitas"]
                motivos += resultado["agrupados"]
        if etapas and not deixa_a_comissao:
            alocacao.remover_varias_alocacoes(
                **comum, alocacao_ids=[i.id for i in etapas], idempotency_key=chave("desaloca")
            )
        for item in AlocacaoAConferencia.objects.filter(
            pk__in=[comissao.identificador(i) for i in conferencias], membro=sai, ativo=True
        ):
            if AlocacaoAConferencia.objects.filter(
                membro=assume, edital_id=item.edital_id, perfil_id=item.perfil_id, ativo=True
            ).exists():
                continue
            alocacao.alocar_a_conferencia(
                **comum,
                membro_id=str(assume.id),
                edital_id=str(item.edital_id),
                perfil_id=str(item.perfil_id) if item.perfil_id else None,
                idempotency_key=chave(f"confere:{item.id}"),
            )
            if not deixa_a_comissao:
                alocacao.revogar_alocacao_a_conferencia(
                    **comum, alocacao_id=str(item.id), idempotency_key=chave(f"revoga:{item.id}")
                )
        if deixa_a_comissao:
            comissao.remover_membro(**comum, membro_id=str(sai.id), idempotency_key=chave("sai"))
    return {
        "sai": sai,
        "assume": assume,
        "passaram": passaram,
        "sem_avaliador": sem_avaliador,
        "motivos": motivos,
    }
