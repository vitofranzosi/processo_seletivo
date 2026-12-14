from types import SimpleNamespace

from django.test import override_settings

from processo_seletivo.shared.origem import origem_confiavel


def _request(**meta):
    return SimpleNamespace(META=meta)


def test_cabecalho_forjado_e_ignorado_sem_proxy_declarado():
    pedido = _request(REMOTE_ADDR="192.0.2.1", HTTP_X_FORWARDED_FOR="198.51.100.8")
    with override_settings(PORTAL_ATRAS_DE_PROXY=False):
        assert origem_confiavel(pedido) == "192.0.2.1"


def test_proxy_declarado_usa_o_primeiro_valor_sobrescrito():
    pedido = _request(REMOTE_ADDR="192.0.2.1", HTTP_X_FORWARDED_FOR="198.51.100.8, 192.0.2.2")
    with override_settings(PORTAL_ATRAS_DE_PROXY=True):
        assert origem_confiavel(pedido) == "198.51.100.8"


def test_origem_ausente_permanece_ausente():
    with override_settings(PORTAL_ATRAS_DE_PROXY=False):
        assert origem_confiavel(_request()) == ""
