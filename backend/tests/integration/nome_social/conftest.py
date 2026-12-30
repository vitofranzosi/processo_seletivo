"""A inscrição de Maria, enviada pelo comando."""

import pytest

from tests.fixtures.cancelamento import enviar
from tests.fixtures.papel_de_producao import como_producao

__all__ = ["como_producao"]


@pytest.fixture
def inscricao_enviada(inscricao_de_maria):
    return enviar(inscricao_de_maria)
