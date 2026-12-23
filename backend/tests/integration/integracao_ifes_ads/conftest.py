"""As fixtures da integração com o ifes-ads (210): o servidor falso e a chave ligada contra ele."""

from datetime import timedelta

import pytest
from django.utils import timezone

from tests.integration.integracao_ifes_ads.servidor import ServidorDoContrato

SEGREDO = "segredo-de-teste-com-mais-de-32-bytes-0123456789"


@pytest.fixture
def servidor():
    falso = ServidorDoContrato(SEGREDO.encode()).iniciar()
    yield falso
    falso.parar()


@pytest.fixture
def ligada(settings, tmp_path, servidor):
    """A integração ligada contra o servidor falso, com o marco um dia atrás."""
    arquivo = tmp_path / "ifes-ads.segredo"
    arquivo.write_text(SEGREDO + "\n", encoding="utf-8")
    settings.IFES_ADS_CONVERSOES = True
    settings.IFES_ADS_CONVERSOES_URL = servidor.url
    settings.IFES_ADS_CONVERSOES_SEGREDO_ARQUIVO = str(arquivo)
    settings.IFES_ADS_CONVERSOES_DESDE = (timezone.now() - timedelta(days=1)).isoformat()
    settings.IFES_ADS_CONVERSOES_TEMPO_LIMITE_SEGUNDOS = 0.5
    return servidor


@pytest.fixture
def enviada(inscricao_de_maria):
    """A inscrição de Maria enviada no Edital aberto da suíte."""
    from tests.fixtures.cancelamento import enviar

    return enviar(inscricao_de_maria)
