"""A liberação: a operação devolve à fila os eventos em falha definitiva (210, FR-11425).

**Ato, com autor e motivo, e append-only.** A falha definitiva quer dizer que repetir não adianta
sem alguém corrigir a causa: o segredo, o contrato, o conteúdo publicado. Liberar é a operação
afirmar que corrigiu, e o registro diz quem afirmou, quando e por quê.

**O prazo de entrega recomeça na liberação** (FR-11416, D-006), e a escada de intervalos com ele.

**Só o que está em falha definitiva.** O evento entregue é final, e o pendente já vai sozinho:
liberá-lo seria um registro de ato que não teve efeito.
"""

import uuid

from django.db import transaction
from django.utils import timezone

from processo_seletivo.integracao_ifes_ads.application import consultas
from processo_seletivo.integracao_ifes_ads.domain import nomes
from processo_seletivo.integracao_ifes_ads.models import EventoLiberado, LiberacaoDeEventos


class LiberacaoRecusada(Exception):
    """A liberação não se pratica. A mensagem diz por quê, sem dado pessoal."""


def liberar(*, motivo, por, tipo=None, eventos=(), agora=None):
    """Devolve `(liberacao, liberados, ignorados)`; `ignorados` são os pedidos fora de falha."""
    motivo = (motivo or "").strip()
    por = (por or "").strip()
    try:
        eventos = tuple(str(uuid.UUID(str(evento))) for evento in eventos or ())
    except ValueError:
        raise LiberacaoRecusada("identificador de evento inválido") from None
    if not motivo:
        raise LiberacaoRecusada("o motivo é obrigatório")
    if not por:
        raise LiberacaoRecusada("quem libera é obrigatório")
    if bool(tipo) == bool(eventos):
        raise LiberacaoRecusada("informe um tipo ou os identificadores dos eventos, e não os dois")
    if tipo and tipo not in nomes.TIPOS:
        raise LiberacaoRecusada(f"tipo desconhecido: {tipo}")

    candidatos = consultas.em_falha_definitiva()
    if tipo:
        candidatos = candidatos.filter(tipo=tipo)
        criterio = f"tipo={tipo}"
    else:
        candidatos = candidatos.filter(id_evento__in=eventos)
        criterio = f"{len(eventos)} evento(s) por id_evento"
    alvos = list(candidatos.values_list("id_evento", flat=True))
    if not alvos:
        raise LiberacaoRecusada("nenhum evento em falha definitiva corresponde ao pedido")

    with transaction.atomic():
        liberacao = LiberacaoDeEventos.objects.create(
            motivo=motivo,
            liberado_por=por,
            liberado_em=agora or timezone.now(),
            criterio=criterio,
        )
        EventoLiberado.objects.bulk_create(
            EventoLiberado(liberacao=liberacao, evento_id=alvo) for alvo in alvos
        )
    ignorados = len(eventos) - len(alvos) if eventos else 0
    return liberacao, len(alvos), ignorados


__all__ = ["LiberacaoRecusada", "liberar"]
