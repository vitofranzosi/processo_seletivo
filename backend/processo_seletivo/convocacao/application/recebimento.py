"""Registrar que a pessoa entregou os documentos no local: um gesto, opcional (217, FR-12060).

**Uma conferência por documento, sem arquivo.** Quem recebe no balcão olha o que recebe, e por isso
receber e conferir são o mesmo registro. O que faltou vira pendência, com o motivo que a pessoa lê.
Reusa os estados, o portal, a correção com motivo, a autorização e a trilha da `115`.

**Opcional, e nada o cobra** (FR-12061): sem registro nenhum, o aceite passa, e a pessoa fica como
*não dá para saber*. O registro não decide nada: não muda prazo, ocupação nem desfecho (FR-12064).

**O condicional que ninguém marcou fica sem registro**, a não ser que se escreva o que faltou. Quem
recebe nem sempre sabe se ele era devido, e gravar que faltou poria uma pendência em quem não estava
no caso.
"""

from processo_seletivo.convocacao.application import documentos as documentos_app
from processo_seletivo.convocacao.domain import assinatura, nomes
from processo_seletivo.convocacao.domain.documentos import motivo_tem_conteudo
from processo_seletivo.convocacao.domain.forma_de_atender import forma_declarada
from processo_seletivo.convocacao.models import ConferenciaDeDocumento, Convocacao
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    ATENDE_PESSOALMENTE,
    ATENDE_POR_OUTRO_CANAL,
)
from processo_seletivo.shared.api.problems import DomainError

ATO = "CONVOCACAO_RECEBER"


def registrar_recebimento(
    *,
    actor,
    convocacao_id,
    faltaram=None,
    condicionais_recebidos=(),
    motivo_da_substituicao="",
    envio_conferido=None,
    idempotency_key,
    correlation_id,
):
    """Grava o recebimento de uma pessoa e devolve `{"recebidos", "faltaram"}`, em nomes.

    `faltaram` é `{id do item: motivo}`; `condicionais_recebidos`, os ids dos que só se devem em
    certo caso — e dos facultativos — que a pessoa entregou. `envio_conferido` é o Requerimento que
    a tela mostrou a quem comparou a assinatura (242, FR-14464); `None`, de quem não tem tela.

    **Trava o Processo e depois a Inscrição**, na ordem de `documentos.conferir`: o registro fica
    serializado com o desfecho e com a renúncia.
    """
    from processo_seletivo.auditoria.application import record_event
    from processo_seletivo.comissoes.domain.autorizacao import pode_conferir_documentos
    from processo_seletivo.convocacao.application.renuncia import valida
    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
    from processo_seletivo.processos.models import ProcessoSeletivo
    from processo_seletivo.shared.application.commands import command_context
    from processo_seletivo.shared.idempotency import finish_batch, reservar

    faltaram = {str(item): (motivo or "").strip() for item, motivo in (faltaram or {}).items()}
    condicionais = {str(item) for item in condicionais_recebidos}
    motivo_da_substituicao = (motivo_da_substituicao or "").strip()
    with command_context() as agora:
        convocacao = (
            Convocacao.objects.select_related("edital", "versao").filter(pk=convocacao_id).first()
        )
        if convocacao is None or actor is None:
            raise documentos_app.nao_encontrado()
        edital = convocacao.edital
        processo = (
            ProcessoSeletivo.objects.select_for_update()
            .filter(pk=edital.processo_id, institution_scope=actor.institution_scope)
            .first()
        )
        if processo is None:
            raise documentos_app.nao_encontrado()
        base = pode_conferir_documentos(actor, edital, convocacao.perfil_id)
        if base is None:
            raise documentos_app.nao_encontrado()
        ensure_processo_accepts_changes(processo)
        Inscricao.objects.select_for_update().filter(pk=convocacao.inscricao_id).first()
        reserva, _ = reservar(
            actor=actor,
            operation=ATO,
            key=idempotency_key,
            payload={
                "convocacao": str(convocacao.id),
                "faltaram": faltaram,
                "condicionais": sorted(condicionais),
                "substituicao": motivo_da_substituicao,
            },
        )
        if reserva.response_status is not None:
            return reserva.result_payload
        raiz = documentos_app.raiz_da_chamada(convocacao)
        leitura = documentos_app.leitura_da_chamada(raiz)
        forma = forma_declarada(raiz.versao.content, raiz.perfil_id)
        # **Por outro canal, só a assinatura se registra** (242, FR-14462): é a única que segura o
        # aceite, e sem este gesto ela ficaria sem ter como ser dada por recebida.
        a_receber = itens_a_registrar(leitura, forma)
        if forma != ATENDE_PESSOALMENTE and not a_receber:
            raise DomainError(
                nomes.RECEBIMENTO_FORA_DA_ENTREGA_PESSOAL,
                "O Edital desta convocação não manda entregar os documentos pessoalmente: não há "
                "recebimento a registrar.",
                409,
            )
        if valida(convocacao.inscricao_id) is not None:
            raise DomainError(
                nomes.RENUNCIA_CONFIRMADA,
                "Esta pessoa renunciou à vaga: não há mais o que receber dela.",
                409,
            )
        if not documentos_app.em_aberto(documentos_app.vigente_da_chamada(raiz)):
            raise DomainError(
                nomes.CHAMADA_FECHADA,
                "Esta convocação já tem desfecho: o recebimento dela está encerrado.",
                409,
            )
        a_gravar = _a_gravar(
            a_receber,
            faltaram,
            condicionais,
            motivo_da_substituicao,
            envio_conferido,
        )
        gravadas = [
            ConferenciaDeDocumento.objects.create(
                item=lido.item,
                recebido_pessoalmente=True,
                resultado=nomes.PENDENTE if motivo else nomes.CONFORME,
                motivo=motivo,
                conferencia_anterior=lido.conferencia,
                motivo_da_substituicao=motivo_da_substituicao if lido.conferencia else "",
                conferido_por=actor.subject,
                unidade_de_atuacao=actor.institution_scope,
                conferido_em=agora,
            )
            for lido, motivo in a_gravar
        ]
        desfecho = {
            "recebidos": [lido.nome for lido, motivo in a_gravar if not motivo],
            "faltaram": [lido.nome for lido, motivo in a_gravar if motivo],
        }
        if gravadas:
            # **Um evento por gesto, sem o texto dos motivos** (FR-12067): eles podem revelar saúde,
            # renda ou cota, e a trilha tem mais leitores que a conferência.
            record_event(
                actor=actor,
                permission=base.permissao,
                operation=ATO,
                aggregate=convocacao,
                now=agora,
                correlation_id=correlation_id,
                idempotency_key=idempotency_key,
                reason=(
                    f"Recebimento pessoal na chamada {raiz.id}: "
                    f"{len(desfecho['recebidos'])} recebidos, {len(desfecho['faltaram'])} com "
                    "pendência. Requisitos: "
                    + ", ".join(
                        f"{lido.item.requisito_id}{' (pendente)' if motivo else ''}"
                        for lido, motivo in a_gravar
                    )
                    + "."
                ),
                new_state="",
                new_revision=None,
            )
        finish_batch(reserva, 201, desfecho)
        return desfecho


def itens_a_registrar(leitura, forma):
    """O que o registro do recebimento lista, pela forma de atender (217; 242, FR-14462).

    Uma função para a tela e para o comando: por outro canal, só a assinatura do responsável.
    """
    if leitura is None:
        return []
    if forma == ATENDE_PESSOALMENTE:
        return leitura.a_receber
    if forma == ATENDE_POR_OUTRO_CANAL and leitura.assinatura is not None:
        return [leitura.assinatura]
    return []


def _a_gravar(a_receber, faltaram, condicionais, motivo_da_substituicao, envio_conferido=None):
    """`[(item lido, motivo)]` do que muda, com as recusas. Motivo vazio é *recebido*.

    **A assinatura do responsável só se grava marcada** (242, FR-14462), como o condicional: ela
    segura o aceite, e entrar no "tudo recebido" a daria por conferida sem ninguém ter olhado.
    """
    apresentaveis = {str(lido.item.id): lido for lido in a_receber}
    if set(faltaram) - set(apresentaveis) or condicionais - set(apresentaveis):
        raise documentos_app.nao_encontrado()
    if not apresentaveis:
        raise DomainError(
            nomes.NADA_A_RECEBER, "Esta convocação não pede documento a entregar.", 409
        )
    a_gravar = []
    for identidade, lido in apresentaveis.items():
        incondicional = lido.obrigatorio and not lido.condicional and not lido.e_a_assinatura
        marcada = lido.e_a_assinatura and (identidade in condicionais or identidade in faltaram)
        if marcada and lido.requerimento is None:
            raise DomainError(
                assinatura.SEM_REQUERIMENTO,
                "Esta pessoa ainda não enviou o Requerimento de Matrícula, e é ele que o "
                "responsável assina. Os demais documentos podem ser registrados.",
                409,
            )
        if marcada and envio_conferido is not None and envio_conferido != str(lido.requerimento.id):
            # Quem comparou viu outro envio, e talvez outro responsável.
            raise DomainError(
                nomes.VERSAO_SUPERADA,
                "A pessoa atualizou o Requerimento de Matrícula depois que você abriu esta página. "
                "Compare o documento assinado com os dados de agora antes de registrar.",
                409,
            )
        if identidade in faltaram:
            motivo = faltaram[identidade]
            if not motivo_tem_conteudo(motivo):
                raise DomainError(
                    nomes.MOTIVO_DA_CONFERENCIA_OBRIGATORIO,
                    f"Diga o que faltou em «{lido.nome}»: a pessoa convocada lê o motivo.",
                    422,
                    campo=f"motivo-{identidade}",
                )
        elif incondicional or identidade in condicionais:
            motivo = ""
        else:
            continue
        atual = lido.conferencia
        if atual is not None:
            mesma = atual.resultado == (nomes.PENDENTE if motivo else nomes.CONFORME)
            if mesma and atual.motivo == motivo:
                continue
            # O arquivo recusado e o documento em mãos são dois: trocar o julgamento de um pelo do
            # outro não é voltar atrás, e não pede por quê.
            if atual.recebido_pessoalmente and not motivo_da_substituicao:
                raise DomainError(
                    nomes.MOTIVO_DA_SUBSTITUICAO_OBRIGATORIO,
                    "O recebimento desta pessoa já foi registrado. Para mudá-lo, diga por quê.",
                    422,
                    campo="motivo_da_substituicao",
                )
        a_gravar.append((lido, motivo))
    return a_gravar


__all__ = ["ATO", "itens_a_registrar", "registrar_recebimento"]
