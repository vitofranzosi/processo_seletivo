"""O estado de cada evento, lido no banco (210, data-model, "Estado derivado").

A regra é a de `domain/estado.py`, escrita aqui em SQL para que a seleção da execução não percorra
em Python todos os eventos já entregues: eles crescem sem parar, e a cada minuto só os pendentes
importam. `tests/unit/integracao_ifes_ads/test_estado.py` prova a regra; os casos de integração
provam que as duas escritas concordam.
"""

from datetime import timedelta

from django.db.models import (
    Case,
    DateTimeField,
    Exists,
    ExpressionWrapper,
    F,
    IntegerField,
    OuterRef,
    Q,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce

from processo_seletivo.integracao_ifes_ads.domain import nomes
from processo_seletivo.integracao_ifes_ads.models import (
    EventoDeConversao,
    EventoLiberado,
    ResultadoDaEntrega,
    TentativaDeEntrega,
)

_ORDEM_DO_TIPO = Case(
    *(When(tipo=tipo, then=Value(posicao)) for posicao, tipo in enumerate(nomes.TIPOS)),
    output_field=IntegerField(),
)


def _entregue():
    return Exists(
        ResultadoDaEntrega.objects.filter(
            tentativa__evento=OuterRef("pk"), resultado__in=nomes.ENTREGUES
        )
    )


def anotados(eventos=None):
    """Os eventos com a última tentativa, o resultado dela e a última liberação."""
    eventos = EventoDeConversao.objects.all() if eventos is None else eventos
    ultima = TentativaDeEntrega.objects.filter(evento=OuterRef("pk")).order_by("-numero")
    liberacao = (
        EventoLiberado.objects.filter(evento=OuterRef("pk"))
        .order_by("-liberacao__liberado_em")
        .values("liberacao__liberado_em")[:1]
    )
    return eventos.annotate(
        tem_tentativa=Exists(TentativaDeEntrega.objects.filter(evento=OuterRef("pk"))),
        ultimo_resultado=Subquery(ultima.values("resultado__resultado")[:1]),
        ultimo_registro=Subquery(ultima.values("resultado__registrado_em")[:1]),
        proxima_em=Subquery(ultima.values("resultado__proxima_em")[:1]),
        liberado_em=Subquery(liberacao),
        ordem_do_tipo=_ORDEM_DO_TIPO,
        pendente_desde=Coalesce(Subquery(liberacao), F("descoberto_em")),
    )


def _liberado_depois():
    return Q(liberado_em__isnull=False, liberado_em__gt=F("ultimo_registro"))


def _destino_voltou():
    """A última falha deste evento foi de quando o ifes-ads estava fora, e ele voltou (D-014).

    **Fora**: nenhuma entrega nos `SONDA_DO_RETORNO_MINUTOS` antes da falha. **Voltou**: alguma
    entrega depois dela. A primeira condição é o que separa a queda do destino da falha só deste
    evento: um corpo que o ifes-ads recusa sempre com 5xx falha entre entregas dos outros e segue a
    escada, em vez de ser tentado a cada minuto.
    """
    entregas = ResultadoDaEntrega.objects.filter(resultado__in=nomes.ENTREGUES)
    return Exists(entregas.filter(registrado_em__gt=OuterRef("ultimo_registro"))) & ~Exists(
        entregas.filter(
            registrado_em__lte=OuterRef("ultimo_registro"),
            registrado_em__gte=OuterRef("inicio_da_janela"),
        )
    )


def elegiveis(*, agora):
    """Os que a execução pode tentar agora, na ordem dos atos (FR-11418, D-009).

    **A escada governa enquanto o destino está fora; ele de volta, a espera acaba** (D-014). Sem
    isso, depois de três dias fora do ar, cada evento estaria a até seis horas da próxima tentativa,
    e o acúmulo levaria horas para escoar (SC-5202).
    """
    return (
        anotados(EventoDeConversao.objects.exclude(_entregue()))
        .annotate(
            inicio_da_janela=ExpressionWrapper(
                F("ultimo_registro") - timedelta(minutes=nomes.SONDA_DO_RETORNO_MINUTOS),
                output_field=DateTimeField(),
            )
        )
        .annotate(destino_voltou=_destino_voltou())
        .filter(
            Q(tem_tentativa=False)
            | Q(ultimo_resultado__in=nomes.TEMPORARIAS, proxima_em__lte=agora)
            | Q(ultimo_resultado__in=nomes.TEMPORARIAS, destino_voltou=True)
            | (Q(ultimo_resultado__in=nomes.DEFINITIVAS) & _liberado_depois())
        )
        .order_by("ocorrido_em", "ordem_do_tipo", "id_evento")
    )


def sonda(*, agora):
    """O evento à espera mais antigo, se nada foi registrado nos últimos minutos (D-014).

    Com o ifes-ads fora e nenhum ato novo, todos os eventos podem estar no degrau de seis horas. A
    sonda é uma tentativa a cada `SONDA_DO_RETORNO_MINUTOS`, no máximo: a primeira que entregar abre
    a espera dos outros pela regra do retorno, em `elegiveis`.
    """
    recente = agora - timedelta(minutes=nomes.SONDA_DO_RETORNO_MINUTOS)
    if ResultadoDaEntrega.objects.filter(registrado_em__gt=recente).exists():
        return EventoDeConversao.objects.none()
    return (
        anotados(EventoDeConversao.objects.exclude(_entregue()))
        .filter(ultimo_resultado__in=nomes.TEMPORARIAS)
        .order_by("ocorrido_em", "ordem_do_tipo", "id_evento")[:1]
    )


def em_falha_definitiva():
    """Os que esperam a operação: última resposta definitiva e nenhuma liberação depois dela."""
    return (
        anotados(EventoDeConversao.objects.exclude(_entregue()))
        .filter(ultimo_resultado__in=nomes.DEFINITIVAS)
        .exclude(_liberado_depois())
    )


def pendentes():
    """Os que ainda vão ser entregues sem ninguém intervir: nem entregues, nem em falha.

    **Filtro positivo, e não `exclude`.** O evento novo, ou em tentativa, não tem resultado, e o
    `NOT (ultimo_resultado IN (...))` do `exclude` é `NULL` para ele: o PostgreSQL o descartaria, e
    uma fila inteira sem tentativa sumiria da situação e do alerta de pendência antiga.
    """
    return (
        anotados(EventoDeConversao.objects.exclude(_entregue()))
        .filter(
            Q(ultimo_resultado__isnull=True)
            | Q(ultimo_resultado__in=nomes.TEMPORARIAS)
            | (Q(ultimo_resultado__in=nomes.DEFINITIVAS) & _liberado_depois())
        )
        .order_by("pendente_desde", "ocorrido_em", "id_evento")
    )


__all__ = ["anotados", "elegiveis", "em_falha_definitiva", "pendentes", "sonda"]
