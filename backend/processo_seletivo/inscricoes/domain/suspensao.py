"""A suspensão das inscrições, como valor de domínio (194).

A suspensão é **ato** — `SuspensaoDasInscricoes`, append-only —, e a régua do período não lê
tabela: ela é pura, e roda também onde não há banco (a validação do conteúdo, o Assistente). Por
isso quem chama a régua lê a suspensão aberta do Edital e a entrega aqui, já reduzida ao que a
régua precisa saber: desde quando o recebimento está parado, e qual é o número do ato, para a frase
apontar o documento.

"Aberta" é a suspensão sem retomada. Há no máximo uma por Edital (FR-9602), garantida pela trava do
comando e por um gatilho no banco; uma retomada a fecha, e a régua volta a ser a de antes.
"""

from dataclasses import dataclass
from datetime import datetime

#: As operações da trilha (FR-9682).
SUSPENDER_INSCRICOES = "SUSPENDER_INSCRICOES"
RETOMAR_INSCRICOES = "RETOMAR_INSCRICOES"

#: A capacidade, só do Gestor (`QE-1` da 194, FR-9680). Não é a de cancelar: uma é reversível e a
#: outra não, e a matriz de papéis não deve misturá-las.
SUSPENDER = "inscricoes:suspender"

#: O motivo vai ao documento público (`Q-SUS-4` da 194); os limites são os da FR-9603.
MOTIVO_MINIMO = 10
MOTIVO_MAXIMO = 1000


@dataclass(frozen=True)
class Suspensao:
    """A suspensão aberta de um Edital: o que a régua do período precisa dela."""

    desde: datetime
    numero: int
