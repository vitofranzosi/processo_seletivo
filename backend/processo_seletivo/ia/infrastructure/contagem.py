"""Contar os tokens antes de enviar (252, FR-15631, FR-15632; 071, `R-006`).

**Contar é o que impede o corte silencioso**: um servidor de modelo pode descartar o começo do texto
sem avisar, e uma fonte cortada é uma condição omitida que ninguém vê.

**Dois contadores.** O tokenizer do modelo, que vem com o sistema para os modelos conhecidos; e,
fora de produção, a **estimativa** pela proporção que a conferência mediu entre bytes e tokens
naquele serviço. A estimativa existe para que um modelo de outra família possa ser experimentado
antes de o tokenizer dele entrar no sistema. Ela conta de propósito a mais, e a margem foi medida
nos Editais do corpus (`tests/integration/ia/test_margem_da_estimativa.py`).
"""

from __future__ import annotations

import lzma
import math
from dataclasses import dataclass
from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "dados" / "tokenizers"
SUFIXO = ".json.xz"

#: Quanto o molde de conversa acrescenta por mensagem. O que passar disto a conferência mede, e
#: entra no fixo da chamada.
POR_MENSAGEM = 8
#: Abaixo disto do que se contou, o serviço leu menos do que recebeu.
TOLERANCIA = 0.02
#: A proporção entre bytes e tokens muda de um texto para outro: o que se estima leva esta folga
#: para cima, e só se acusa corte abaixo da mesma folga para baixo.
MARGEM_DA_ESTIMATIVA = 0.15
#: A diferença máxima para reconhecer um tokenizer, na leitura do texto longo.
RECONHECIMENTO = 0.03


class SemTokenizer(Exception):
    """Falta a biblioteca `tokenizers`, ou o arquivo do tokenizer."""


def disponiveis() -> tuple[str, ...]:
    """Os tokenizers que vêm com o sistema; nenhum, sem a biblioteca que os lê."""
    if find_spec("tokenizers") is None:
        return ()
    return tuple(sorted(arquivo.name.removesuffix(SUFIXO) for arquivo in PASTA.glob(f"*{SUFIXO}")))


@lru_cache(maxsize=4)
def _embarcado(nome: str):
    # Uma vez por processo: descomprimir e carregar leva cerca de um segundo.
    try:
        from tokenizers import Tokenizer
    except ImportError as falta:
        raise SemTokenizer("a biblioteca `tokenizers` não está instalada") from falta
    arquivo = PASTA / f"{nome}{SUFIXO}"
    if not arquivo.is_file():
        raise SemTokenizer(f"o tokenizer {nome!r} não vem com esta versão do sistema")
    return Tokenizer.from_str(lzma.decompress(arquivo.read_bytes()).decode("utf-8"))


def contar_com(nome: str, texto: str) -> int:
    return len(_embarcado(nome).encode(texto, add_special_tokens=False).ids)


def _bytes(texto: str) -> int:
    return len(texto.encode("utf-8"))


@dataclass(frozen=True)
class Contador:
    """Como contar para o serviço vigente. `tokenizer` vazio é a estimativa por `proporcao`."""

    tokenizer: str = ""
    proporcao: float = 0.0
    por_chamada: int = 0
    por_mensagem: int = POR_MENSAGEM

    @property
    def estimada(self) -> bool:
        return not self.tokenizer

    @property
    def tolerancia(self) -> float:
        """Quanto o serviço pode dizer que leu a menos sem que se acuse corte.

        Na estimativa são as duas folgas: a que se somou e a variação para baixo.
        """
        if not self.estimada:
            return TOLERANCIA
        return 1 - (1 - MARGEM_DA_ESTIMATIVA) / (1 + MARGEM_DA_ESTIMATIVA)

    def texto(self, texto: str) -> int:
        if self.tokenizer:
            return contar_com(self.tokenizer, texto)
        return math.ceil(_bytes(texto) * self.proporcao * (1 + MARGEM_DA_ESTIMATIVA))

    def contar(self, mensagens) -> int:
        mensagens = list(mensagens)
        return (
            sum(self.texto(mensagem["content"]) for mensagem in mensagens)
            + self.por_chamada
            + self.por_mensagem * len(mensagens)
        )


def reconhecer(mensagens, informados: int) -> tuple[str, int]:
    """`(tokenizer, tokens do texto)` do que mais se aproxima do que o serviço disse, ou `("", 0)`.

    Comparado num texto longo, em que o molde da conversa e o esquema da saída somem na diferença.
    """
    melhor = ("", 0)
    menor = RECONHECIMENTO
    for nome in disponiveis():
        texto = sum(contar_com(nome, mensagem["content"]) for mensagem in mensagens)
        diferenca = abs(informados - texto) / max(informados, 1)
        if diferenca <= menor:
            melhor, menor = (nome, texto), diferenca
    return melhor


def proporcao(mensagens, informados: int) -> float:
    return informados / max(sum(_bytes(mensagem["content"]) for mensagem in mensagens), 1)
