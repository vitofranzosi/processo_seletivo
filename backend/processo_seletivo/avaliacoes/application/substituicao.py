"""Uma pessoa assume as atribuições de outra, com as avaliações pendentes (250, FR-15314, FR-15315).

Numa transação, e com os comandos que já existem: incluir, alocar, retirar as Atribuições pendentes,
distribuí-las a quem assume, e só então tirar a alocação de quem sai. **Quem decide cada avaliação é
a distribuição**: impedimento, exposição a parecer (165) e conflito de agenda (179) recusam ali, e o
que ela recusar fica sem avaliador, dito no resultado. Ninguém recebe por cima de uma regra, e a
concluída não é tocada — a retirada nem a alcança.
"""

from django.db import transaction
from django.utils import timezone

from processo_seletivo.avaliacoes.application import distribuicao
from processo_seletivo.avaliacoes.models import Atribuicao, Avaliacao, Impedimento
from processo_seletivo.comissoes.application import alocacao, comissao
from processo_seletivo.comissoes.application.equipe import (
    chave_do_passo,
    membros_por_subject,
)
from processo_seletivo.comissoes.domain.etapas import etapa_vigente
from processo_seletivo.comissoes.models import (
    AlocacaoAConferencia,
    AlocacaoEtapa,
    Funcao,
    MembroComissao,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.api.problems import DomainError


def _pendentes(membro, edital_id, etapa_id):
    return list(
        Atribuicao.objects.filter(membro=membro, edital_id=edital_id, etapa_id=etapa_id, ativo=True)
        .exclude(avaliacao__estado=Avaliacao.Estado.CONCLUIDA)
        .order_by("inscricao__protocolo", "id")
        .values_list("id", "inscricao_id")
    )


def _esperam_avaliacao(edital, etapa_id, inscricao_ids):
    """Das inscrições pendentes, as que ainda pedem avaliação nesta Etapa.

    A cancelada, a eliminada antes, a que perdeu o efeito e a que já tem Resultado não esperam mais
    ninguém. A distribuição recusa o pedido inteiro por uma só delas, e a troca de um avaliador não
    pode depender de nenhuma ter mudado de situação no meio do certame.
    """
    from processo_seletivo.coincidencias.application.participacao import aferir
    from processo_seletivo.resultados.application.prontidao import panorama_da_etapa

    etapa = etapa_vigente(edital, etapa_id)
    if etapa is None or not inscricao_ids:
        return set()
    panorama = panorama_da_etapa(edital=edital, etapa=etapa, exigir_periodo=False)
    a_reavaliar = {inscricao for inscricao, _ in panorama["reavaliacoes"]}
    esperam = set(inscricao_ids) & set(panorama["participantes"])
    esperam -= set(panorama["resultados"]) - a_reavaliar
    afericao = aferir(
        edital_id=edital.id,
        instante=timezone.now(),
        inscricoes=Inscricao.objects.filter(pk__in=esperam),
    )
    return esperam - {*afericao.inscricoes_substituidas, *afericao.inscricoes_sem_efeito}


def previa(*, sai, subject, alocacoes):
    """Antes de confirmar: quantas pendentes passam, e quantas a regra vai recusar (FR-15317).

    Conta o que já se sabe por linha: o impedimento e a inscrição que a pessoa já avalia ou avaliou.
    O choque de horário só a distribuição conhece, e o texto da tela o ressalva.
    """
    passam = recusadas = 0
    for item in alocacoes:
        esperam = _esperam_avaliacao(
            item.edital,
            item.etapa_id,
            [i for _, i in _pendentes(sai, item.edital_id, item.etapa_id)],
        )
        ja_avalia = Atribuicao.objects.filter(
            membro__identity_subject=subject,
            edital_id=item.edital_id,
            etapa_id=item.etapa_id,
            inscricao_id__in=esperam,
            ativo=True,
        ).values_list("inscricao_id", flat=True)
        impedidas = Impedimento.objects.filter(
            identity_subject=subject, inscricao_id__in=esperam
        ).values_list("inscricao_id", flat=True)
        fora = {*ja_avalia, *impedidas}
        recusadas += len(fora)
        passam += len(esperam) - len(fora)
    return {"passam": passam, "recusadas": recusadas}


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
        # **Quem sai só deixa de presidir no fim.** Pode ser quem está praticando o ato, sem outro
        # papel: rebaixada no começo, ela perderia no meio a base que autoriza o resto. E só ela é
        # rebaixada: a outra presidência, quando há, não está em causa.
        passa_a_presidir = presidencia and sai.funcao == Funcao.PRESIDENTE
        if passa_a_presidir:
            if assume.funcao != Funcao.PRESIDENTE:
                comissao.alterar_funcao(
                    **comum,
                    membro_id=assume.id,
                    funcao=Funcao.PRESIDENTE,
                    idempotency_key=chave("presidencia"),
                )
        elif deixa_a_comissao and sai.funcao == Funcao.PRESIDENTE:
            # A recusa de sempre, antes de mover trabalho: a comissão não fica sem presidente.
            comissao._exigir_presidencia_apos(
                sai.processo, sai, nova_funcao=None, alocacoes_sobrevivem=False
            )
        passaram, motivos, sem_avaliador = 0, [], 0
        etapas = list(
            AlocacaoEtapa.objects.filter(
                pk__in=[comissao.identificador(i) for i in alocacoes], membro=sai, ativo=True
            )
            .select_related("edital")
            .order_by("edital_id", "etapa_id")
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
                esperam = _esperam_avaliacao(item.edital, item.etapa_id, [i for _, i in pendentes])
                if esperam:
                    resultado = distribuicao.distribuir(
                        **comum,
                        edital_id=item.edital_id,
                        etapa_id=item.etapa_id,
                        membro_ids=[assume.id],
                        inscricao_ids=[i for _, i in pendentes if i in esperam],
                        idempotency_key=chave(f"distribui:{par}"),
                    )
                    passaram += resultado["feitas"]
                    sem_avaliador += len(esperam) - resultado["feitas"]
                    motivos += resultado["agrupados"]
        if etapas and not deixa_a_comissao:
            alocacao.remover_varias_alocacoes(
                **comum, alocacao_ids=[i.id for i in etapas], idempotency_key=chave("desaloca")
            )
        for item in AlocacaoAConferencia.objects.filter(
            pk__in=[comissao.identificador(i) for i in conferencias], membro=sai, ativo=True
        ):
            if not AlocacaoAConferencia.objects.filter(
                membro=assume, edital_id=item.edital_id, perfil_id=item.perfil_id, ativo=True
            ).exists():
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
        elif passa_a_presidir:
            comissao.alterar_funcao(
                **comum,
                membro_id=sai.id,
                funcao=Funcao.MEMBRO,
                idempotency_key=chave("deixa-de-presidir"),
            )
    return {
        "sai": sai,
        "assume": assume,
        "passaram": passaram,
        "sem_avaliador": sem_avaliador,
        "motivos": motivos,
    }
