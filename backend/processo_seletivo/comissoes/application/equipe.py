"""Atos que reúnem os da comissão numa transação só (250, FR-15306, FR-15313).

**Nenhuma regra nova.** Cada função chama os comandos que já existem — incluir, alterar a função,
alocar —, com as recusas, a trilha e a idempotência deles. O que muda é o conjunto: ou tudo entra,
ou nada. A substituição, que também passa avaliações, mora em `avaliacoes/application`, porque a
dependência entre os dois apps vai naquele sentido.
"""

import hashlib

from django.db import transaction

from processo_seletivo.comissoes.application import alocacao, comissao
from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.shared.api.problems import DomainError


def chave_do_passo(chave, passo):
    """Uma chave de idempotência por passo, derivada da do ato, no tamanho que a reserva aceita."""
    return hashlib.sha256(f"{chave}:{passo}".encode()).hexdigest()


def membros_por_subject(processo_id, subjects):
    return {
        m.identity_subject: m
        for m in MembroComissao.objects.filter(
            processo_id=processo_id, ativo=True, identity_subject__in=list(subjects)
        )
    }


def compor(
    *, actor, processo_id, entradas, preside="", atuacao=None, idempotency_key, correlation_id
):
    """Inclui as pessoas, dá a presidência a quem foi escolhida e aloca cada uma às suas Etapas.

    `entradas` são `(subject, rótulo)`; `atuacao` é `{(edital_id, etapa_id): [subject]}`. A
    presidência entra antes das alocações, que a exigem. Quem já integra fica como está, e recebe
    as Etapas pedidas.
    """
    atuacao = {par: list(quem) for par, quem in (atuacao or {}).items() if quem}
    subjects = [subject for subject, _ in entradas]
    if not subjects:
        raise DomainError("selecao_vazia", "Escolha ao menos uma pessoa.", 422)
    if preside and preside not in subjects:
        raise DomainError("presidencia_fora", "Quem preside tem de estar entre as escolhidas.", 422)
    comum = {"actor": actor, "processo_id": processo_id, "correlation_id": correlation_id}
    with transaction.atomic():
        comissao.adicionar_varios(
            **comum,
            entradas=entradas,
            funcao=Funcao.MEMBRO,
            idempotency_key=chave_do_passo(idempotency_key, "pessoas"),
        )
        membros = membros_por_subject(processo_id, subjects)
        if preside:
            comissao.alterar_funcao(
                **comum,
                membro_id=membros[preside].id,
                funcao=Funcao.PRESIDENTE,
                idempotency_key=chave_do_passo(idempotency_key, "presidencia"),
            )
        for (edital_id, etapa_id), quem in sorted(atuacao.items(), key=str):
            alocacao.alocar_varios(
                **comum,
                membro_ids=[membros[s].id for s in quem if s in membros],
                edital_id=edital_id,
                etapa_id=etapa_id,
                idempotency_key=chave_do_passo(idempotency_key, f"{edital_id}:{etapa_id}"),
            )
    return membros


def passar_presidencia(
    *, actor, processo_id, membro_id, preside_junto=False, idempotency_key, correlation_id
):
    """Quem passa a presidir, e o que acontece com quem presidia: vira membro ou preside junto.

    Nunca remove ninguém (FR-15313): sair da comissão é outra operação, com a conferência dela. A
    nova presidência entra **antes** de a outra sair, porque o domínio recusa a comissão com
    trabalho distribuído e sem presidente.
    """
    comum = {"actor": actor, "processo_id": processo_id, "correlation_id": correlation_id}
    with transaction.atomic():
        nova, _ = comissao.alterar_funcao(
            **comum,
            membro_id=membro_id,
            funcao=Funcao.PRESIDENTE,
            idempotency_key=chave_do_passo(idempotency_key, "nova"),
        )
        if not preside_junto:
            atuais = MembroComissao.objects.filter(
                processo_id=processo_id, ativo=True, funcao=Funcao.PRESIDENTE
            ).exclude(pk=nova.pk)
            # Quem pratica o ato vai por último: rebaixada antes, perderia a base para o resto.
            for atual in sorted(atuais, key=lambda m: m.identity_subject == actor.subject):
                comissao.alterar_funcao(
                    **comum,
                    membro_id=atual.id,
                    funcao=Funcao.MEMBRO,
                    idempotency_key=chave_do_passo(idempotency_key, f"sai:{atual.id}"),
                )
    return nova
