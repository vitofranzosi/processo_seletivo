"""O que uma conversa com o serviço devolve, qualquer que seja o adaptador (252; 071)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Devolucao:
    """O que o serviço devolveu.

    `raciocinio` existe só até ser descartado por quem chamou: não vai à troca, à tela nem ao log
    (`FR-1492` da `071`).

    `instalacao`, `servidor` e `substitutos` são o que o LiteLLM diz nos cabeçalhos sobre **quem**
    respondeu (FR-15608). `modelo` não serve para isso ali: ele reescreve o campo com o nome que foi
    pedido, e dois servidores sob o mesmo nome ficariam iguais. A instalação também não prova que os
    pesos não mudaram (FR-15637): ela é a identidade do cadastro no LiteLLM.
    """

    texto: str
    modelo: str
    tokens_de_entrada: int | None = None
    tokens_de_saida: int | None = None
    termino: str = ""
    custo: float | None = None
    provedor: str = ""
    raciocinio: str = field(default="", repr=False)
    instalacao: str = ""
    servidor: str = ""
    substitutos: int = 0
