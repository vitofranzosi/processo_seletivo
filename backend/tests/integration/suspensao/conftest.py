"""Os Editais da suspensão: o de período aberto é o `selecao` da suíte; aqui, o que não designa."""

import pytest

from tests.fixtures.publicacao import publish_original


@pytest.fixture
def edital_publicado_sem_periodo(api_client, manager_headers, process_payload):
    """Publicado, sem Evento designado como período: não recebe inscrição pelo GPS (FR-9673)."""
    return publish_original(api_client, manager_headers, process_payload)
