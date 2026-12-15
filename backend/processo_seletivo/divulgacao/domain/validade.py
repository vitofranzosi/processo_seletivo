"""As contas da validade do processo seletivo — calendário e condição, sem banco (187, T-013).

**A contagem é de data a data** (D-005; Lei 9.784/1999, art. 66, § 3º, a confirmar pela área
jurídica): N meses depois, no mesmo dia do mês; sem esse dia, no último dia do mês. O fim é o
**último instante** do dia do término na zona institucional, como na janela recursal
(`recursos/domain/janela.py`, `contar`) — quem convoca às 23h59 do último dia está dentro, e o
segundo seguinte já não está. Sem adiamento para dia útil: o Edital não publica calendário de
feriados.

**A prorrogação multiplica o período sobre o início, e não soma sobre o término.** 31/08 + 6 meses é
28/02; prorrogada, 31/08 + 12 meses é 31/08. Somar 6 meses sobre 28/02 daria 28/08 — um dia de
validade perdido por um ajuste de fim de mês que nenhum Edital quis (FR-8919).

**A condição é derivada a cada leitura, e nunca gravada** (D-003). Expirar não é transição: ninguém
pratica ato nenhum, o tempo passa. O estado do Edital e o do Processo não mudam.
"""

import calendar
from dataclasses import dataclass
from datetime import date, datetime, time

from processo_seletivo.editais.domain import validade as regra_da_validade
from processo_seletivo.shared.tempo import ZONA

NAO_ESTRUTURADA = "NAO_ESTRUTURADA"
AGUARDANDO_RESULTADO = "AGUARDANDO_RESULTADO"
INICIO_PENDENTE = "INICIO_PENDENTE"
VIGENTE = "VIGENTE"
EXPIRADA = "EXPIRADA"

# Decisão do usuário de 15/12/2026: a proximidade do término se sinaliza com 60 dias.
DIAS_DE_ANTECEDENCIA = 60


def somar_meses(inicio: date, meses: int) -> date:
    """`inicio` + `meses`, de data a data, com o último dia do mês quando o dia não existe."""
    total = inicio.month - 1 + int(meses)
    ano, mes = inicio.year + total // 12, total % 12 + 1
    return date(ano, mes, min(inicio.day, calendar.monthrange(ano, mes)[1]))


def termino(inicio: date, regra: dict, prorrogacoes: int = 0) -> date:
    """O último dia da validade com `prorrogacoes` períodos acrescentados, contados do início."""
    return somar_meses(inicio, regra_da_validade.meses(regra) * (1 + int(prorrogacoes)))


def fim_do_dia(dia: date) -> datetime:
    """O último instante de `dia` na zona institucional."""
    return datetime.combine(dia, time.max, tzinfo=ZONA)


def inicio_do_dia(dia: date) -> datetime:
    """O primeiro instante de `dia` na zona institucional — o de um fato registrado só pela data."""
    return datetime.combine(dia, time.min, tzinfo=ZONA)


def data_institucional(instante: datetime) -> date:
    """A data civil de um instante na zona institucional — nunca a do fuso do servidor."""
    return instante.astimezone(ZONA).date()


def restantes(regra: dict, usadas: int):
    """Quantas prorrogações ainda cabem: um inteiro, ou `None` quando o Edital não diz.

    `VEZES_NAO_DECLARADAS` com nenhuma usada tem **uma** determinável — a primeira, que o Edital
    autoriza sem dúvida (D-007); depois dela, a resposta é `None`: depende de definição
    institucional."""
    forma = regra.get("extension")
    if forma == regra_da_validade.NAO_PREVISTA:
        return 0
    if forma == regra_da_validade.UMA_UNICA_VEZ:
        return max(0, 1 - usadas)
    return 1 if usadas == 0 else None


def recusa_da_prorrogacao(regra: dict, usadas: int):
    """O código da recusa pela regra, ou `None` quando a próxima prorrogação é admissível."""
    forma = regra.get("extension")
    if forma == regra_da_validade.NAO_PREVISTA:
        return "prorrogacao_nao_prevista"
    if forma == regra_da_validade.UMA_UNICA_VEZ and usadas >= 1:
        return "prorrogacao_esgotada"
    if forma == regra_da_validade.VEZES_NAO_DECLARADAS and usadas >= 1:
        return "prorrogacao_sem_definicao_institucional"
    return None


@dataclass(frozen=True)
class Situacao:
    """O que se sabe da validade de um Edital num instante. Nada aqui é gravado."""

    condicao: str
    regra: dict | None = None
    inicio: date | None = None
    termino: date | None = None
    fim: datetime | None = None
    usadas: int = 0
    restantes: int | None = 0
    limite_potencial: date | None = None
    dias_restantes: int | None = None

    @property
    def proxima_do_fim(self) -> bool:
        return (
            self.condicao == VIGENTE
            and self.dias_restantes is not None
            and self.dias_restantes <= DIAS_DE_ANTECEDENCIA
        )

    @property
    def estruturada(self) -> bool:
        return self.condicao != NAO_ESTRUTURADA


def condicao(*, regra, inicio: date | None, usadas: int, ha_definitiva: bool, agora: datetime):
    """A `Situacao` derivada da regra e dos fatos (FR-8917)."""
    if regra is None:
        return Situacao(condicao=NAO_ESTRUTURADA)
    if inicio is None:
        return Situacao(
            condicao=INICIO_PENDENTE if ha_definitiva else AGUARDANDO_RESULTADO,
            regra=regra,
            restantes=restantes(regra, 0),
        )
    fim_atual = termino(inicio, regra, usadas)
    fim_instante = fim_do_dia(fim_atual)
    sobram = restantes(regra, usadas)
    limite = termino(inicio, regra, usadas + sobram) if sobram else None
    expirada = agora > fim_instante
    return Situacao(
        condicao=EXPIRADA if expirada else VIGENTE,
        regra=regra,
        inicio=inicio,
        termino=fim_atual,
        fim=fim_instante,
        usadas=usadas,
        restantes=sobram,
        limite_potencial=limite,
        dias_restantes=None if expirada else (fim_atual - data_institucional(agora)).days,
    )
