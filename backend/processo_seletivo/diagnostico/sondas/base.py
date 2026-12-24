"""O que toda verificação recebe e devolve (222, FR-12407, FR-12410).

Uma sonda é uma função `(contexto) -> Leitura`. Ela **lê**; quem mede, limita, captura a exceção e
grava é `application/executar.py`. Uma sonda que levanta exceção não vira "falha": vira "não
verificado", com a classe do erro (FR-12411). "Falha" é só quando a própria sonda concluiu que o
componente não funciona (FR-12412).
"""

import time
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Contexto:
    agora: datetime
    conjunto: str
    # Instante, no relógio monotônico, em que esta verificação precisa ter terminado (D-004). O
    # tempo-limite é cooperativo: quem fala com a rede o repassa à biblioteca, e quem percorre uma
    # lista o confere entre um item e outro.
    prazo: float

    def resta(self) -> float:
        return max(self.prazo - time.monotonic(), 0.0)

    def esgotou(self) -> bool:
        return time.monotonic() >= self.prazo


@dataclass(frozen=True)
class Leitura:
    situacao: str
    # Uma frase: o que foi feito e, quando houver um degrau seguinte, o que isso não prova
    # (FR-12410). Sem segredo, sem dado pessoal, e endereço só como servidor e porta.
    evidencia: str
