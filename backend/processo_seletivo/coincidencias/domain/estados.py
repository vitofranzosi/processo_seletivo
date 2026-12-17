"""Estado observável derivado dos atos; nenhuma flag concorrente é persistida (182, FR-8422)."""

from dataclasses import dataclass
from enum import StrEnum


class EstadoDoCaso(StrEnum):
    DETECTADO = "DETECTADO"
    AGUARDANDO_EVIDENCIA = "AGUARDANDO_EVIDENCIA"
    EM_ANALISE = "EM_ANALISE"
    AGUARDANDO_MANIFESTACAO = "AGUARDANDO_MANIFESTACAO"
    # Decidido é terminal desde a `193` (D-001): a decisão vale na confirmação, sem prazo de
    # revisão a correr. O `DEFINITIVO` da `182` separava "decidido, no prazo de revisão" de
    # "decidido de vez"; sem o prazo, os dois eram o mesmo estado com dois nomes.
    DECIDIDO = "DECIDIDO"
    EM_REVISAO = "EM_REVISAO"
    # Uma das identidades cancelou a inscrição dentro do prazo, e o universo vigente ficou com uma
    # só (190, FR-9226). Não há coincidência a decidir, e o caso não é trabalho de ninguém.
    DISSOLVIDO = "DISSOLVIDO"

    @property
    def rotulo(self) -> str:
        """O nome que a tela mostra: o valor é para o código, e a fila exibia o valor cru."""
        return ROTULOS[self]


#: Os mesmos nomes do filtro da fila, para que a coluna e o filtro digam a mesma coisa.
ROTULOS = {
    EstadoDoCaso.DETECTADO: "Detectado",
    EstadoDoCaso.AGUARDANDO_EVIDENCIA: "Aguardando evidência",
    EstadoDoCaso.EM_ANALISE: "Em análise",
    EstadoDoCaso.AGUARDANDO_MANIFESTACAO: "Aguardando manifestação",
    EstadoDoCaso.DECIDIDO: "Decidido",
    EstadoDoCaso.EM_REVISAO: "Em revisão",
    EstadoDoCaso.DISSOLVIDO: "Dissolvido",
}


#: Os estados em que o caso não é trabalho pendente: decidido, ou sem coincidência.
ENCERRADOS = frozenset({EstadoDoCaso.DECIDIDO, EstadoDoCaso.DISSOLVIDO})


@dataclass(frozen=True)
class SinaisDoCaso:
    tem_solicitacao: bool = False
    janela_de_evidencia_aberta: bool = False
    identidades_sem_evidencia: bool = False
    aguarda_manifestacao: bool = False
    tem_decisao_vigente: bool = False
    decisao_cobre_universo: bool = True
    tem_revisao_pendente: bool = False
    # Menos de duas identidades no universo vigente (190, FR-9226): vence todos os outros sinais,
    # porque não há mais coincidência sobre a qual evidência, decisão ou revisão falariam.
    dissolvido: bool = False


def derivar_estado(sinais: SinaisDoCaso) -> EstadoDoCaso:
    if sinais.dissolvido:
        return EstadoDoCaso.DISSOLVIDO
    if sinais.tem_revisao_pendente:
        return EstadoDoCaso.EM_REVISAO
    if sinais.tem_decisao_vigente:
        if not sinais.decisao_cobre_universo:
            return EstadoDoCaso.EM_ANALISE
        return EstadoDoCaso.DECIDIDO
    if not sinais.tem_solicitacao:
        return EstadoDoCaso.DETECTADO
    if sinais.janela_de_evidencia_aberta and sinais.identidades_sem_evidencia:
        return EstadoDoCaso.AGUARDANDO_EVIDENCIA
    if sinais.aguarda_manifestacao:
        return EstadoDoCaso.AGUARDANDO_MANIFESTACAO
    return EstadoDoCaso.EM_ANALISE
