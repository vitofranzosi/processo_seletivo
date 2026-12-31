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
#: Quanto o tokenizer pode errar no texto longo, descontado o que o serviço acrescenta por chamada.
#: Bem abaixo da `TOLERANCIA`: um parecido, de outra família, faria toda resposta parecer cortada.
RECONHECIMENTO = 0.005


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


def reconhecer(curta, longa) -> tuple[str, int, int]:
    """`(tokenizer, tokens do texto longo, acréscimo por chamada)`, ou `("", 0, 0)`.

    Cada prova é `(mensagens, tokens que o serviço disse ter lido)`. **São duas porque uma não
    separa as causas**: o molde da conversa e o esquema custam o mesmo num texto curto e num longo,
    e a diferença de vocabulário cresce com o texto. A curta mede o acréscimo; a longa, o
    vocabulário.
    """
    melhor = ("", 0, 0)
    menor = RECONHECIMENTO
    if not (curta[1] and longa[1]):
        return melhor
    for nome in disponiveis():
        contados = [
            sum(contar_com(nome, mensagem["content"]) for mensagem in mensagens)
            for mensagens, _ in (curta, longa)
        ]
        acrescimo = curta[1] - contados[0]
        diferenca = abs(longa[1] - contados[1] - acrescimo) / longa[1]
        if diferenca <= menor:
            melhor, menor = (nome, contados[1], acrescimo), diferenca
    return melhor


def proporcao(mensagens, informados: int) -> float:
    return informados / max(sum(_bytes(mensagem["content"]) for mensagem in mensagens), 1)
