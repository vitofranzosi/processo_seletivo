import importlib
import os
from unittest import mock

import pytest
from django.core.exceptions import ImproperlyConfigured


@pytest.mark.parametrize(
    "nome",
    [
        "LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS",
        "LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS",
        "LDAP_IFES_LIMITE_LOGIN",
        "LDAP_IFES_LIMITE_ORIGEM",
        "LDAP_IFES_JANELA_SEGUNDOS",
    ],
)
def test_numero_ldap_invalido_nomeia_a_variavel(nome):
    with mock.patch.dict(os.environ, {nome: "nao-e-numero"}, clear=False):
        with pytest.raises(ImproperlyConfigured) as recusa:
            importlib.reload(importlib.import_module("config.settings.base"))
    assert nome in str(recusa.value)
    importlib.reload(importlib.import_module("config.settings.base"))
