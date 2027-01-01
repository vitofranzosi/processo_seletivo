"""Cada fato lido uma vez só durante a abertura de uma página (247, FR-14950, D-006).

A página da pessoa no Apoio pergunta a mesma coisa a muitos lugares: o que o portal mostra, o que se
pode recorrer, o que falta na convocação. Cada um lê por si, e a mesma linha do banco era buscada
dezenas de vezes. Dentro do bloco, a resposta de uma função marcada com `uma_vez` é guardada; fora
dele, a função é a de sempre.

**Não é cache** (a mesma razão da memória da versão vigente, `160`): a memória morre com a página,
e a abertura seguinte lê tudo de novo. **Só leitura**: nenhum comando abre o bloco, e
`tests/test_leitura_unica.py` recusa quem o abrir fora da lista.
"""

import contextvars
import functools
import uuid
from contextlib import contextmanager
from datetime import datetime

from django.db.models import Model

_MEMORIA = contextvars.ContextVar("leitura_unica", default=None)


@contextmanager
def leitura_unica():
    """Abre a memória da página, com a da versão vigente e a da suspensão (160, 194).

    Aberta dentro de outra, usa a que já existe: é a mesma página.
    """
    if _MEMORIA.get() is not None:
        yield
        return
    from processo_seletivo.publicacoes.application.selectors import versao_vigente_da_requisicao

    ficha = _MEMORIA.set({})
    try:
        with versao_vigente_da_requisicao():
            yield
    finally:
        _MEMORIA.reset(ficha)


def _chave(valor):
    """Só o que identifica sem ambiguidade: registro pela chave dele, e valor simples por si.

    O instante entra por igualdade: a mesma hora é a mesma pergunta, e outra hora é outra (277).
    """
    if isinstance(valor, Model):
        return (type(valor), valor.pk) if valor.pk is not None else None
    if valor is None or isinstance(valor, bool | int | str | uuid.UUID | datetime):
        return (type(valor), valor)
    if isinstance(valor, list | tuple | set | frozenset):
        partes = [_chave(item) for item in valor]
        return None if None in partes else (list, tuple(sorted(partes, key=repr)))
    return None


def uma_vez(funcao):
    """Guarda a resposta enquanto durar o bloco.

    Argumento que não se reconhece (um conteúdo) não se adivinha: a função roda. A
    lista volta em cópia, para que quem acrescente algo a uma linha não mude a leitura do vizinho.
    """

    @functools.wraps(funcao)
    def lida(*args, **kwargs):
        memoria = _MEMORIA.get()
        if memoria is None:
            return funcao(*args, **kwargs)
        chave = _chave_de(funcao, args, kwargs)
        if chave is None:
            return funcao(*args, **kwargs)
        if chave not in memoria:
            memoria[chave] = funcao(*args, **kwargs)
        return _copia(memoria[chave])

    return lida


def lembrar(funcao, resposta, *args, **kwargs):
    """Guarda de uma vez o que uma leitura em lote já trouxe, para as de um registro só que virão.

    Fora do bloco, ou para função que não é das guardadas, não faz nada.
    """
    memoria = _MEMORIA.get()
    original = getattr(funcao, "__wrapped__", None)
    if memoria is None or original is None:
        return
    if (chave := _chave_de(original, args, kwargs)) is not None:
        memoria[chave] = resposta


def _chave_de(funcao, args, kwargs):
    partes = [_chave(v) for v in args] + [_chave(v) for _, v in sorted(kwargs.items())]
    if any(parte is None for parte in partes):
        return None
    return (funcao, len(args), tuple(sorted(kwargs)), tuple(partes))


def _copia(resposta):
    if isinstance(resposta, list):
        return [dict(item) if isinstance(item, dict) else item for item in resposta]
    return dict(resposta) if isinstance(resposta, dict) else resposta


__all__ = ["leitura_unica", "lembrar", "uma_vez"]
