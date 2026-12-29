"""O registro de quem consultou (236, FR-13802, decisão 003).

A trilha guarda quem abriu, quando e **qual registro** — nunca o e-mail nem o que se digitou.
Reabrir em 15 minutos não repete a linha: quem volta à página durante um atendimento fez uma
consulta só.
"""

import uuid
from datetime import timedelta

from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.shared import requisicao

CONSULTAR = "apoio:consultar"
REENVIAR = "apoio:reenviar"
OPERACAO = "APOIO_CONSULTAR"
JANELA = timedelta(minutes=15)

#: O espaço dos identificadores de quem é da equipe: o `subject` é texto, e a trilha pede UUID.
_ESPACO = uuid.UUID("5b0d6a0e-4c0f-4f7a-9a0f-2f1d6f6b2360")


class PessoaDaEquipe:
    """O agregado da consulta a alguém da equipe. O nome da classe é o tipo gravado na trilha."""

    def __init__(self, subject):
        self.pk = uuid.uuid5(_ESPACO, subject)


class EnderecoSemConta:
    """O agregado da consulta a um endereço: o identificador é o do pedido, e nunca o endereço."""

    def __init__(self, pedido_id):
        self.pk = pedido_id


class CodigoDeReferencia:
    def __init__(self, codigo):
        self.pk = uuid.uuid5(_ESPACO, "referencia:" + codigo)


def registrar(ator, agregado, *, motivo=""):
    agora = timezone.now()
    tipo = agregado.__class__.__name__
    if RegistroAuditoria.objects.filter(
        aggregate_type=tipo,
        aggregate_id=agregado.pk,
        operation=OPERACAO,
        actor_subject=ator.subject,
        occurred_at__gt=agora - JANELA,
    ).exists():
        return
    record_event(
        actor=ator,
        permission=CONSULTAR,
        operation=OPERACAO,
        aggregate=agregado,
        now=agora,
        correlation_id=requisicao.correlacao() or str(agregado.pk),
        reason=motivo,
        new_state="",
        new_revision=None,
    )
