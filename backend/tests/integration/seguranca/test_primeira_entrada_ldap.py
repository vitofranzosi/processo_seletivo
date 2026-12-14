from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import close_old_connections, connection

from processo_seletivo.seguranca.autenticacao import IdentidadeAutenticada, resolver_pessoa
from processo_seletivo.seguranca.models import IdentidadeExterna

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(connection.vendor != "postgresql", reason="corrida real exige PostgreSQL"),
]


def test_duas_primeiras_entradas_concorrentes_criam_uma_associacao():
    largada = Barrier(2)
    identidade = IdentidadeAutenticada(
        "ifes-ad", "identificador-concorrente", "Pessoa", "pessoa@example.test"
    )

    def resolver(_):
        close_old_connections()
        largada.wait()
        try:
            return resolver_pessoa(identidade)[0].pk
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        pessoas = list(executor.map(resolver, range(2)))

    assert pessoas[0] == pessoas[1]
    assert (
        IdentidadeExterna.objects.filter(
            provedor="ifes-ad", identificador="identificador-concorrente"
        ).count()
        == 1
    )
