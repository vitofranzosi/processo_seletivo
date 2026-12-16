"""A situação do comunicado: publicado, ou sem efeito — derivada, nunca gravada (FR-9444, D-003).

O ato que torna outro sem efeito aponta para ele; a situação do alvo é a existência desse ato. O
alvo não muda: os bytes, os resumos, o endereço e o registro ficam como estavam.
"""

from dataclasses import dataclass

PUBLICADO = "PUBLICADO"
SEM_EFEITO = "SEM_EFEITO"


@dataclass(frozen=True)
class Situacao:
    """`numero`, `publicado_em` e `motivo` são do ato que tornou este sem efeito, quando há."""

    numero: int | None = None
    publicado_em: object = None
    motivo: str = ""

    @property
    def codigo(self):
        return SEM_EFEITO if self.numero is not None else PUBLICADO

    @property
    def sem_efeito(self):
        return self.numero is not None

    @property
    def rotulo(self):
        """ "Sem efeito (nº 2)" — palavra, nunca só cor (UX-1205). Os que valem não levam marca."""
        return f"Sem efeito (nº {self.numero})" if self.sem_efeito else ""


def da_linha(numero, publicado_em, motivo):
    """A situação a partir das colunas da junção à esquerda (T-019)."""
    return Situacao(numero=numero, publicado_em=publicado_em, motivo=motivo or "")
