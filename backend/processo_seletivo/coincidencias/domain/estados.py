"""Estado observável derivado dos atos; nenhuma flag concorrente é persistida (182, FR-8422)."""

from dataclasses import dataclass
from enum import StrEnum


class EstadoDoCaso(StrEnum):
    DETECTADO = "DETECTADO"
    AGUARDANDO_EVIDENCIA = "AGUARDANDO_EVIDENCIA"
    EM_ANALISE = "EM_ANALISE"
    AGUARDANDO_MANIFESTACAO = "AGUARDANDO_MANIFESTACAO"
    DECIDIDO = "DECIDIDO"
    EM_REVISAO = "EM_REVISAO"
    DEFINITIVO = "DEFINITIVO"


@dataclass(frozen=True)
class SinaisDoCaso:
    tem_solicitacao: bool = False
    janela_de_evidencia_aberta: bool = False
    identidades_sem_evidencia: bool = False
    aguarda_manifestacao: bool = False
    tem_decisao_vigente: bool = False
    decisao_cobre_universo: bool = True
    tem_revisao_pendente: bool = False
    revisao_encerrada: bool = False


def derivar_estado(sinais: SinaisDoCaso) -> EstadoDoCaso:
    if sinais.tem_revisao_pendente:
        return EstadoDoCaso.EM_REVISAO
    if sinais.tem_decisao_vigente:
        if not sinais.decisao_cobre_universo:
            return EstadoDoCaso.EM_ANALISE
        return EstadoDoCaso.DEFINITIVO if sinais.revisao_encerrada else EstadoDoCaso.DECIDIDO
    if not sinais.tem_solicitacao:
        return EstadoDoCaso.DETECTADO
    if sinais.janela_de_evidencia_aberta and sinais.identidades_sem_evidencia:
        return EstadoDoCaso.AGUARDANDO_EVIDENCIA
    if sinais.aguarda_manifestacao:
        return EstadoDoCaso.AGUARDANDO_MANIFESTACAO
    return EstadoDoCaso.EM_ANALISE
