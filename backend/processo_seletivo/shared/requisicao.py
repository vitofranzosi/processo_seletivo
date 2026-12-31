"""O que se sabe da requisição em curso, sem a requisição na mão (235).

A correlação só existia em `request.correlation_id`, e por isso não chegava ao log: nenhum `logger`
do domínio recebe a requisição, e nem deveria. Aqui ela fica numa variável de contexto, que o
formatador do log e o registro das tentativas leem.

**O código de referência é a correlação, encurtada** (decisão 004 da `235`): a mesma requisição dá
sempre o mesmo código, e ele existe com o banco fora do ar.
"""

import hashlib
from contextlib import contextmanager
from contextvars import ContextVar

from django.utils import timezone

#: O alfabeto do protocolo da inscrição, pela mesma razão: o código é ditado ao telefone e copiado à
#: mão, e `0`/`O` e `1`/`I`/`L` se confundem.
ALFABETO = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
COMPRIMENTO = 8

_correlacao = ContextVar("correlacao_da_requisicao", default="")
_chegada = ContextVar("chegada_da_requisicao", default=None)
_ato = ContextVar("ato_em_curso", default=None)


@contextmanager
def em_curso(correlacao):
    """A requisição, do começo ao fim. Fora dela, não há correlação nem ato."""
    marcas = (_correlacao.set(correlacao), _chegada.set(timezone.now()), _ato.set(None))
    try:
        yield
    finally:
        for variavel, marca in zip((_correlacao, _chegada, _ato), marcas, strict=True):
            variavel.reset(marca)


def correlacao():
    return _correlacao.get()


def chegada():
    """O instante em que o pedido chegou, e não o de agora: é o que prova o antes e o depois."""
    return _chegada.get() or timezone.now()


def anotar_ato(ato):
    """O ato que falhou por dentro, para a página de erro dizer ao registro o que se fazia."""
    _ato.set(ato)


def ato_em_curso():
    return _ato.get()


def referencia(correlacao_da_requisicao):
    """`7KQ2-M4XD`, a partir do identificador da requisição; vazio quando não há identificador."""
    if not correlacao_da_requisicao:
        return ""
    numero = int.from_bytes(hashlib.sha256(str(correlacao_da_requisicao).encode()).digest())
    letras = []
    for _ in range(COMPRIMENTO):
        numero, resto = divmod(numero, len(ALFABETO))
        letras.append(ALFABETO[resto])
    return "".join(letras[:4]) + "-" + "".join(letras[4:])


def normalizar_referencia(digitado):
    """O código como a pessoa o copiou — com espaço, sem traço, em minúscula —, ou vazio."""
    limpo = "".join(letra for letra in str(digitado).upper() if letra.isalnum())
    if len(limpo) != COMPRIMENTO or any(letra not in ALFABETO for letra in limpo):
        return ""
    return f"{limpo[:4]}-{limpo[4:]}"
