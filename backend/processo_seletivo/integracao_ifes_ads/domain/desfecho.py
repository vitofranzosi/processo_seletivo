"""O desfecho da convocação no vocabulário do contrato (FR-11411).

**Indeferimento e reclassificação vão como `outros`, de propósito.** Os dois quase sempre decorrem
da modalidade de concorrência (a cota não comprovada, a lista trocada), e a modalidade é dado
sensível por associação: cota racial, PcD. Para medir a campanha, basta saber que a pessoa não
ocupou a vaga.
"""

from processo_seletivo.convocacao.domain import nomes as convocacao

OCUPOU_VAGA = "ocupou_vaga"
NAO_OCUPOU_VAGA = "nao_ocupou_vaga"

DO_CONTRATO = {
    convocacao.ACEITE: (OCUPOU_VAGA, "aceite"),
    convocacao.REGULARIZACAO: (OCUPOU_VAGA, "regularizacao"),
    convocacao.DESISTENCIA_EXPRESSA: (NAO_OCUPOU_VAGA, "desistencia"),
    convocacao.NAO_ATENDIMENTO: (NAO_OCUPOU_VAGA, "nao_atendimento"),
    convocacao.INERCIA: (NAO_OCUPOU_VAGA, "inercia"),
    convocacao.INDEFERIMENTO: (NAO_OCUPOU_VAGA, "outros"),
    convocacao.RECLASSIFICACAO: (NAO_OCUPOU_VAGA, "outros"),
}


class EspecieSemCorrespondencia(Exception):
    """Uma espécie de desfecho que o contrato não conhece: a tabela acima ficou para trás."""


def resultado_e_motivo(especie):
    try:
        return DO_CONTRATO[especie]
    except KeyError:
        raise EspecieSemCorrespondencia(especie) from None


__all__ = [
    "DO_CONTRATO",
    "EspecieSemCorrespondencia",
    "NAO_OCUPOU_VAGA",
    "OCUPOU_VAGA",
    "resultado_e_motivo",
]
