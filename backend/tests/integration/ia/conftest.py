"""O serviço simulado, o cofre do caso e o Administrador institucional (252)."""

import pytest

from processo_seletivo.ia.infrastructure import cofre
from processo_seletivo.seguranca.acessos import ESCOPO_INSTITUCIONAL
from processo_seletivo.seguranca.domain import Actor
from tests.fixtures.servico_de_ia import litellm  # noqa: F401


@pytest.fixture
def cofre_do_caso(settings, tmp_path):
    settings.IA_CHAVE_DE_CIFRA_ARQUIVO = str(tmp_path / "segredos" / "ia.chave")
    cofre.criar_arquivo()
    return tmp_path / "segredos" / "ia.chave"


@pytest.fixture
def ator():
    return Actor("pessoa-de-teste-252", ESCOPO_INSTITUCIONAL, frozenset({"ia:administrar"}))
