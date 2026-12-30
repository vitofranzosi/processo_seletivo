"""A verificação do serviço de IA (252, FR-15641)."""
# ruff: noqa: F811 — as fixtures vêm de outros módulos, e o pytest as pede pelo nome.

import pytest
from django.utils import timezone

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.sondas import ia
from processo_seletivo.duvidas.application import habilitacao
from processo_seletivo.ia.models import EstadoDoServico
from tests.fixtures.ia_configurada import configurar
from tests.fixtures.servico_de_ia import CHAVE, litellm  # noqa: F401
from tests.integration.diagnostico.conftest import contexto
from tests.integration.ia.conftest import ator, cofre_do_caso  # noqa: F401

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.usefixtures("cofre_do_caso"),
]


@pytest.fixture
def em_uso(litellm, ator, monkeypatch):
    configurar(ator, litellm)
    monkeypatch.setattr(habilitacao, "piloto_atende", lambda: True)
    litellm.pedidos.clear()
    return litellm


def test_sem_servico_ou_sem_ninguem_usando_nao_se_aplica(litellm, ator, settings):
    settings.ASSISTENTE_PILOTO = settings.ASSISTENTE_NA_PAGINA_DO_EDITAL = False
    assert ia.servico_de_ia(contexto()).situacao == nomes.NAO_SE_APLICA
    configurar(ator, litellm)
    litellm.pedidos.clear()
    assert ia.servico_de_ia(contexto()).situacao == nomes.NAO_SE_APLICA
    assert litellm.pedidos == []


def test_no_ar_e_operacional_sem_conversar_com_o_modelo(em_uso):
    lida = ia.servico_de_ia(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert "Não prova a qualidade" in lida.evidencia
    assert em_uso.pedidos and em_uso.conversas == []


def _chave_recusada(simulado):
    simulado.chaves = set()


def _sem_o_modelo(simulado):
    simulado.modelos = {"outro": {"mode": "chat", "id": "x"}}


def _outra_instalacao(simulado):
    simulado.modelos["conversa-27b"]["id"] = "inst-nova"


def _suspenso(simulado):
    EstadoDoServico.objects.update(suspenso_em=timezone.now())


@pytest.mark.parametrize(
    ("mudar", "frase"),
    [
        (_chave_recusada, "recusou a chave"),
        (_sem_o_modelo, "não oferece mais o modelo"),
        (_outra_instalacao, "trocou a instalação"),
        (_suspenso, "Suspenso"),
    ],
)
def test_o_que_exige_alguem_e_atencao_e_nunca_falha(em_uso, mudar, frase):
    mudar(em_uso)
    lida = ia.servico_de_ia(contexto())
    assert lida.situacao == nomes.ATENCAO
    assert frase in lida.evidencia
    assert CHAVE not in lida.evidencia
