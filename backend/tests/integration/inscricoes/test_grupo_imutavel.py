"""O grupo escolhido não muda depois do envio, nem pelo banco (204, T006; FR-10808).

Não há gatilho novo: o da `0007` recusa qualquer `UPDATE` na Inscrição enviada, e a coluna nova já
nasce coberta. Este arquivo existe para que uma lista de colunas, se um dia o gatilho ganhar uma,
não a esqueça.
"""

import uuid

import pytest
from django.db import DatabaseError, connection, transaction

from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.papel_de_producao import como_producao  # noqa: F401
from tests.integration.inscricoes.test_enviada_imutavel import enviada  # noqa: F401

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.skipif(connection.vendor != "postgresql", reason="o gatilho é do PostgreSQL"),
]


def test_o_grupo_da_enviada_nao_muda(enviada, como_producao):  # noqa: F811
    with (
        como_producao(),
        pytest.raises(DatabaseError, match="submitted enrollment"),
        transaction.atomic(),
    ):
        Inscricao.objects.filter(pk=enviada.pk).update(grupo_id=uuid.uuid4())

    enviada.refresh_from_db()
    assert enviada.grupo_id is None


def test_o_grupo_do_rascunho_muda(inscricao_de_maria, como_producao):  # noqa: F811
    grupo = uuid.uuid4()
    with como_producao():
        Inscricao.objects.filter(pk=inscricao_de_maria.pk).update(grupo_id=grupo)

    inscricao_de_maria.refresh_from_db()
    assert inscricao_de_maria.grupo_id == grupo
