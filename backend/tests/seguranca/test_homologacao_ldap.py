import pytest
from django.test import override_settings

from processo_seletivo.interface import identidade
from tests.fixtures.provedor_ldap import CAMINHO


@pytest.mark.parametrize(
    ("seletor", "provedor", "esperados"),
    [
        (True, CAMINHO, ["demonstracao", "institucional"]),
        (True, "", ["demonstracao"]),
        (False, CAMINHO, ["institucional"]),
        (False, "", []),
    ],
)
def test_metodos_de_homologacao_sao_compostos_sem_fallback(seletor, provedor, esperados):
    with override_settings(
        AMBIENTE_DE_PRODUCAO=False,
        INTERFACE_SELETOR_IDENTIDADE=seletor,
        GESTAO_PROVEDOR_INSTITUCIONAL=provedor,
    ):
        assert identidade.metodos_disponiveis() == esperados
