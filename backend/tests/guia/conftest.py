"""As fixtures do Guia do GPS (203)."""

import pytest

from processo_seletivo.processos.models import Edital
from processo_seletivo.treinamento.models import CenarioDeTreinamento
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.guia import usar_o_demonstrativo
from tests.fixtures.treinamento import carregar


@pytest.fixture
def catalogo_de_teste(monkeypatch):
    return usar_o_demonstrativo(monkeypatch)


@pytest.fixture
def cenario(settings, raiz_de_arquivos):
    """Monta **um** cenário de treinamento e devolve o Edital dele (dois no mesmo banco colidem)."""
    settings.CENARIOS_DE_TREINAMENTO = True
    settings.SORTEIO_FONTE_DE_DEMONSTRACAO = True
    settings.INTERFACE_SELETOR_IDENTIDADE = True

    def montar(codigo):
        saida = carregar(codigo, autoridade=str(AUTORIDADE_DA_SUITE))
        assert f"{codigo}  CRIADO" in saida, saida
        manifesto = CenarioDeTreinamento.objects.get(codigo=codigo)
        return Edital.objects.get(processo=manifesto.processo)

    return montar
