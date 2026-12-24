"""O que os testes do diagnóstico compartilham: o contexto de uma sonda e um correio falso (222)."""

import time

import pytest
from django.db import connection
from django.utils import timezone

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.sondas.base import Contexto

# O servidor de correio de mentira, que a tela da `223` também usa.
from tests.fixtures.correio_falso import correio_falso  # noqa: F401

# A fixture que troca para o papel de runtime, vista por todos os casos deste diretório.
from tests.fixtures.papel_de_producao import como_producao  # noqa: E402, F401

so_no_postgresql = pytest.mark.skipif(
    connection.vendor != "postgresql", reason="a verificação lê o catálogo do PostgreSQL"
)


def contexto(*, agora=None, conjunto=nomes.COMPLETA, segundos=5.0):
    return Contexto(
        agora=agora or timezone.now(), conjunto=conjunto, prazo=time.monotonic() + segundos
    )


@pytest.fixture
def logs():
    """O que os registradores da aplicação escreveram no caso, já no formato que vai ao journal.

    O `caplog` não serve: o registrador `processo_seletivo` não propaga, de propósito. Aqui um
    manipulador próprio recebe o mesmo registro e o formata com o formatador de produção — que é o
    que decide o que sai, inclusive a pilha de uma exceção.
    """
    import logging

    from processo_seletivo.shared.observability import JsonFormatter

    linhas = []

    class _Coletor(logging.Handler):
        def emit(self, registro):
            linhas.append(self.format(registro))

    coletor = _Coletor()
    coletor.setFormatter(JsonFormatter())
    registrador = logging.getLogger("processo_seletivo")
    registrador.addHandler(coletor)
    yield linhas
    registrador.removeHandler(coletor)
