"""O descarte das tentativas e dos envios vencidos (235, FR-13740 a FR-13742).

Dois prazos, os dois do ambiente: o de quem tem conta, e o do endereço que nunca concluiu a
autenticação, que pode ser de um terceiro por erro de digitação e por isso sai antes.
"""

from datetime import timedelta

from django.conf import settings
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone


def cortes(agora=None):
    """`(quem tem conta, quem nunca concluiu)`: o que for anterior a cada instante já venceu."""
    agora = agora or timezone.now()
    return (
        agora - timedelta(days=settings.APOIO_RETENCAO_DIAS),
        agora - timedelta(days=settings.APOIO_RETENCAO_SEM_CONTA_DIAS),
    )


def dias_sem_conta():
    """O prazo que as telas dizem: o do endereço sem conta, ou o geral, se for menor."""
    return min(settings.APOIO_RETENCAO_SEM_CONTA_DIAS, settings.APOIO_RETENCAO_DIAS)


def concluiu(campo):
    """O endereço de `campo` é de uma conta, ou já usou um código (decisão 008 da `235`)."""
    from processo_seletivo.identidade.models import CandidateEmail, DesafioDeAcesso

    return Exists(CandidateEmail.objects.filter(email_canonico=OuterRef(campo))) | Exists(
        DesafioDeAcesso.objects.filter(email_canonico=OuterRef(campo), consumido_em__isnull=False)
    )


def _apagar(modelo, instante, agora):
    geral, sem_conta = cortes(agora)
    so_endereco = Q(pessoa="") & ~Q(endereco="")
    vencidos = modelo.objects.filter(
        Q(**{f"{instante}__lt": geral})
        | (Q(**{f"{instante}__lt": sem_conta}) & so_endereco & ~concluiu("endereco"))
    )
    # As chaves primeiro: o `DELETE` do Django não aceita o `EXISTS` correlacionado em toda versão.
    return modelo.objects.filter(pk__in=list(vencidos.values_list("pk", flat=True))).delete()[0]


def apagar_tentativas_vencidas(agora=None):
    from processo_seletivo.apoio.models import TentativaNaoConcluida

    return _apagar(TentativaNaoConcluida, "ocorrida_em", agora)


def apagar_envios_vencidos(agora=None):
    from processo_seletivo.apoio.models import EnvioDeMensagem

    return _apagar(EnvioDeMensagem, "iniciado_em", agora)


__all__ = [
    "apagar_envios_vencidos",
    "apagar_tentativas_vencidas",
    "concluiu",
    "cortes",
    "dias_sem_conta",
]
