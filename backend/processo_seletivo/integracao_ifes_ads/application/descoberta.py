"""A descoberta: os atos gravados desde o marco que ainda não viraram evento (210, D-002, D-003).

**Só `SELECT`, e sem trava nenhuma** (FR-11401). As tabelas de origem são append-only ou imutáveis
depois do ato, e a role de runtime não tem o `UPDATE` que um `FOR UPDATE` exigiria. O ato praticado
durante a leitura fica para a execução seguinte.

**Antijunção, e não marca d'água.** Cada origem é lida contra o registro de eventos, e não a partir
do último instante visto: a transação que grava um ato com o instante do começo dela, e confirma
depois de a descoberta passar, seria pulada por uma marca d'água, e aqui não é.

**O marco é a única porta do tempo** (FR-11406): o que aconteceu antes dele nunca é descoberto,
ainda que a integração seja ligada depois.
"""

from django.db.models import Exists, OuterRef
from django.utils import timezone

from processo_seletivo.convocacao.domain import nomes as convocacao
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.inscricoes.models import CancelamentoDaInscricao, Inscricao
from processo_seletivo.integracao_ifes_ads.domain import nomes
from processo_seletivo.integracao_ifes_ads.domain.identidade import id_evento
from processo_seletivo.integracao_ifes_ads.models import EventoDeConversao
from processo_seletivo.processos.models import AtoAdministrativo
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

# : As operações sobre o Edital que mudam a situação do retrato
# (`processos/application/finalizacao.py`).
OPERACOES_DO_EDITAL = {"ENCERRAR": nomes.ENCERRADO, "CANCELAR": nomes.CANCELADO}

#: As convocações que entram no funil (FR-11404, FR-11405): a original, para vaga ou suplência.
ESPECIES_CONVOCADAS = (convocacao.VAGA_INICIAL, convocacao.SUPLENCIA)


def _ja_registrado(tipo_origem, referencia="pk"):
    return Exists(
        EventoDeConversao.objects.filter(tipo_origem=tipo_origem, origem_id=OuterRef(referencia))
    )


def _versoes(desde, agora):
    """Publicação e retificação: cada versão consolidada que passou a valer (D-003).

    **A versão rematerializada não conta.** Uma retificação refaz as versões das vigências futuras
    já marcadas, com o mesmo `valid_from` e `materialized_at` maior; a vigente é a mais nova. A
    antiga nunca foi enviada, porque ainda não valia quando foi superada (a vigência não é
    retroativa).

    **A versão que passaria a valer depois do encerramento ou do cancelamento também não conta.**
    Uma retificação com vigência futura continua materializada quando o Edital é encerrado ou
    cancelado antes dela; enviada, ela chegaria ao ifes-ads como `PUBLICADO` depois do
    `CANCELADO`, e o Edital pareceria reaberto.
    """
    superada = VersaoConsolidada.objects.filter(
        edital_id=OuterRef("edital_id"),
        valid_from=OuterRef("valid_from"),
        materialized_at__gt=OuterRef("materialized_at"),
    )
    finalizado_antes = AtoAdministrativo.objects.filter(
        aggregate_type="Edital",
        aggregate_id=OuterRef("edital_id"),
        operation__in=tuple(OPERACOES_DO_EDITAL),
        occurred_at__lte=OuterRef("valid_from"),
    )
    linhas = (
        VersaoConsolidada.objects.filter(valid_from__gte=desde, valid_from__lte=agora)
        .filter(
            ~Exists(superada),
            ~Exists(finalizado_antes),
            ~_ja_registrado(nomes.VERSAO_CONSOLIDADA),
        )
        .values_list("id", "edital_id", "valid_from")
    )
    for origem_id, edital_id, instante in linhas:
        yield nomes.EDITAL_ATUALIZADO, nomes.VERSAO_CONSOLIDADA, origem_id, edital_id, instante


def _atos_do_edital(desde):
    """Encerramento e cancelamento, pelo ato append-only, e só de Edital que chegou a valer."""
    publicado = VersaoConsolidada.objects.filter(
        edital_id=OuterRef("aggregate_id"), valid_from__lte=OuterRef("occurred_at")
    )
    linhas = (
        AtoAdministrativo.objects.filter(
            aggregate_type="Edital",
            operation__in=tuple(OPERACOES_DO_EDITAL),
            occurred_at__gte=desde,
        )
        .filter(Exists(publicado), ~_ja_registrado(nomes.ATO_ADMINISTRATIVO))
        .values_list("id", "aggregate_id", "occurred_at")
    )
    for origem_id, edital_id, instante in linhas:
        yield nomes.EDITAL_ATUALIZADO, nomes.ATO_ADMINISTRATIVO, origem_id, edital_id, instante


def _inscricoes(desde):
    linhas = (
        Inscricao.objects.filter(submitted_at__isnull=False, submitted_at__gte=desde)
        .filter(~_ja_registrado(nomes.INSCRICAO))
        .values_list("id", "edital_id", "submitted_at")
    )
    for origem_id, edital_id, instante in linhas:
        yield nomes.INSCRICAO_ENVIADA, nomes.INSCRICAO, origem_id, edital_id, instante


def _cancelamentos(desde):
    linhas = (
        CancelamentoDaInscricao.objects.filter(cancelada_em__gte=desde)
        .filter(~_ja_registrado(nomes.CANCELAMENTO))
        .values_list("id", "inscricao__edital_id", "cancelada_em")
    )
    for origem_id, edital_id, instante in linhas:
        yield nomes.INSCRICAO_CANCELADA, nomes.CANCELAMENTO, origem_id, edital_id, instante


def _convocacoes(desde):
    linhas = (
        Convocacao.objects.filter(
            convocacao_anterior__isnull=True,
            especie__in=ESPECIES_CONVOCADAS,
            criado_em__gte=desde,
        )
        .filter(~_ja_registrado(nomes.CONVOCACAO))
        .values_list("id", "edital_id", "criado_em")
    )
    for origem_id, edital_id, instante in linhas:
        yield nomes.CONVOCADA, nomes.CONVOCACAO, origem_id, edital_id, instante


def _desfechos(desde):
    linhas = (
        DesfechoDaConvocacao.objects.filter(registrado_em__gte=desde)
        .filter(~_ja_registrado(nomes.DESFECHO))
        .values_list("id", "convocacao__edital_id", "registrado_em")
    )
    for origem_id, edital_id, instante in linhas:
        yield nomes.DESFECHO_DA_CONVOCACAO, nomes.DESFECHO, origem_id, edital_id, instante


def atos_novos(*, desde, agora):
    """Os atos elegíveis sem evento, como tuplas `(tipo, tipo_origem, origem_id, edital,
    instante)`."""
    yield from _versoes(desde, agora)
    yield from _atos_do_edital(desde)
    yield from _inscricoes(desde)
    yield from _cancelamentos(desde)
    yield from _convocacoes(desde)
    yield from _desfechos(desde)


def descobrir(*, desde, agora=None):
    """Registra como evento cada ato novo. Devolve quantos foram registrados."""
    agora = agora or timezone.now()
    eventos = [
        EventoDeConversao(
            id_evento=id_evento(tipo=tipo, tipo_origem=tipo_origem, origem_id=origem_id),
            tipo=tipo,
            tipo_origem=tipo_origem,
            origem_id=origem_id,
            edital_id=edital_id,
            ocorrido_em=instante,
            descoberto_em=agora,
        )
        for tipo, tipo_origem, origem_id, edital_id, instante in atos_novos(
            desde=desde, agora=agora
        )
    ]
    # `ignore_conflicts`: a chave primária determinística e a restrição de origem são a última
    # porta contra o evento duplicado, se duas descobertas um dia escaparem da trava global.
    EventoDeConversao.objects.bulk_create(eventos, batch_size=500, ignore_conflicts=True)
    return len(eventos)


__all__ = ["ESPECIES_CONVOCADAS", "OPERACOES_DO_EDITAL", "atos_novos", "descobrir"]
