"""O comprovante de que a entrega da convocação se completou (213, FR-11720 a FR-11723).

**Nasce no ato que completa, e não de uma varredura** (D-004). O fato tem instante certo: o último
documento, ou o Requerimento de Matrícula. Descobri-lo depois mandaria comprovante de entrega antiga
no dia em que a feature entrasse.

**Uma vez por entrega completa, sem contar nada.** Só o ato que supriu uma falta pode completar, e a
trava da Inscrição, que o envio já toma, põe os dois últimos envios em fila: o primeiro encontra a
entrega incompleta, e o segundo a completa. O índice único é a última porta.

**A falha daqui nunca é falha do envio** (FR-11723): tudo corre num ponto de salvamento.
"""

import logging
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import transaction

from processo_seletivo.avisos.application.faltas import de_modalidade, faltas_da
from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.domain import recebimento as texto
from processo_seletivo.avisos.domain.lembrete import REQUERIMENTO
from processo_seletivo.publicacoes.application import atendimento as atendimento_do_edital

logger = logging.getLogger("processo_seletivo.avisos")

REGRA = (
    "Comprovante automático: a cada vez que a entrega da convocação se completa (213, FR-11720)."
)


def ao_receber_documento(convocacao, apresentacao, *, estado_anterior, agora):
    """Depois de gravada a apresentação de `item`; `estado_anterior` é o do item antes dela."""
    from processo_seletivo.convocacao.domain import nomes as da_convocacao

    if estado_anterior in (da_convocacao.ITEM_A_APRESENTAR, da_convocacao.ITEM_PENDENTE):
        _ao_receber(
            convocacao, apresentacao.id, agora=agora, item=(apresentacao.item_id, estado_anterior)
        )


def ao_receber_requerimento(inscricao, requerimento, *, agora):
    """Depois do envio. Sem convocação em aberto, ele é da inscrição, e não de uma entrega."""
    from processo_seletivo.convocacao.application.selectors import chamada_em_aberto

    _ao_receber(lambda: chamada_em_aberto(inscricao), requerimento.id, agora=agora)


def _ao_receber(convocacao, ato_id, *, agora, item=None):
    from processo_seletivo.avisos.application.comando import envio_habilitado

    if not envio_habilitado():
        return
    try:
        with transaction.atomic():
            convocacao = convocacao() if callable(convocacao) else convocacao
            if convocacao is not None:
                _registrar(convocacao, ato_id, agora=agora, item=item)
    except Exception as erro:  # noqa: BLE001 — o envio da pessoa não depende do e-mail
        # Só o tipo: a mensagem de um erro de dado traz o dado.
        logger.error(
            "O comprovante de recebimento do ato %s não foi criado: %s.",
            ato_id,
            type(erro).__name__,
        )


def _registrar(convocacao, ato_id, *, agora, item):
    from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso
    from processo_seletivo.convocacao.application.avisar import certame_parado
    from processo_seletivo.convocacao.application.comunicar import link_da_convocacao
    from processo_seletivo.convocacao.application.resposta import resposta_da
    from processo_seletivo.identidade.application.endereco import endereco_da_inscricao
    from processo_seletivo.unidades.application import identificacao

    if certame_parado(convocacao.edital):
        return
    resposta = resposta_da(convocacao)
    if not _completou(resposta, item):
        return
    inscricao, edital = convocacao.inscricao, convocacao.edital
    endereco = endereco_da_inscricao(inscricao)
    if not endereco:
        return
    unidade = atendimento_do_edital.do_edital(edital)
    assunto, corpo = texto.compor(
        instituicao=identificacao.SIGLA_DA_INSTITUICAO,
        assinatura=unidade.rotulo,
        edital=f"Edital {edital.number}/{edital.year}",
        recebidos=_recebidos(resposta, agora=agora),
        se_for_o_caso=faltas_da(resposta).se_for_o_caso,
        link=link_da_convocacao(settings.ENDERECO_DO_PORTAL, inscricao.id),
        atendimento=unidade.canal(),
    )
    aviso = Aviso.objects.create(
        edital=edital,
        institution_scope=edital.institution_scope,
        origem=nomes.RECEBIMENTO,
        motivo=nomes.PRIMEIRO_AVISO,
        justificativa=REGRA,
        perfil_id=convocacao.perfil_id,
        marco_id=convocacao.marco_id,
        lista_id=convocacao.lista_id,
        assunto=assunto,
        corpo=corpo,
        solicitado_por=nomes.SUJEITO_DO_DESPACHO,
        solicitado_em=agora,
        idempotency_key=f"recebimento:{ato_id}",
        correlation_id=f"recebimento:{ato_id}",
    )
    DestinatarioDoAviso.objects.create(
        aviso=aviso,
        inscricao=inscricao,
        convocacao=convocacao,
        elegibilidade=nomes.ELEGIVEL,
        endereco=endereco,
    )


def _completou(resposta, item):
    """O ato supriu uma falta, e não sobrou nenhuma (FR-11720, SC-5503)."""
    from processo_seletivo.convocacao.domain import nomes as da_convocacao

    documentos = resposta.documentos
    if resposta.por_apresentar or resposta.desconformes or resposta.requerimento.falta_na_chamada:
        return False
    if not documentos.recebe_arquivo and any(lido.obrigatorio for lido in documentos.pedidos):
        # O que se leva ao balcão o sistema só sabe pelo registro da comissão (217).
        if not documentos.entrega_registrada:
            return False
    if item is None:
        return resposta.requerimento.pedido_na_chamada
    item_id, estado_anterior = item
    lido = next(lido for lido in documentos.itens if lido.item.id == item_id)
    # O condicional que ninguém deu por devido não era falta: enviá-lo não completa nada.
    return lido.obrigatorio and (
        not lido.condicional or estado_anterior == da_convocacao.ITEM_PENDENTE
    )


def _recebidos(resposta, *, agora):
    from processo_seletivo.convocacao.domain import nomes as da_convocacao
    from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar

    fuso = ZoneInfo(settings.TIME_ZONE)

    def quando(instante):
        return apresentar(instante, agora, fuso).data_e_hora

    recebidos = []
    for lido in resposta.documentos.pedidos:
        if lido.estado in (da_convocacao.ITEM_PENDENTE, da_convocacao.ITEM_NAO_SE_APLICA):
            continue
        if lido.recebido_no_local:
            em = lido.conferencia.conferido_em
        elif lido.vigente is not None:
            em = lido.aproveitada["em"] if lido.aproveitada else lido.vigente.apresentado_em
        else:
            continue
        recebidos.append(texto.Recebido(lido.nome, quando(em), de_modalidade(lido.item)))
    if resposta.requerimento.pedido_na_chamada:
        recebidos.append(texto.Recebido(REQUERIMENTO, quando(resposta.requerimento.enviado_em)))
    return tuple(recebidos)


def motivo_para_nao_enviar(destinatario, *, agora):
    """Por que o comprovante não deve sair agora, ou `""`: ninguém mais vai conferir a entrega."""
    from processo_seletivo.convocacao.application.avisar import certame_parado

    return certame_parado(destinatario.convocacao.edital)


__all__ = ["ao_receber_documento", "ao_receber_requerimento", "motivo_para_nao_enviar"]
