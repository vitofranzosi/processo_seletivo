from types import SimpleNamespace

from django.test import override_settings

from processo_seletivo.shared.origem import origem_confiavel


def _request(**meta):
    return SimpleNamespace(META=meta)


def test_cabecalho_forjado_e_ignorado_sem_proxy_declarado():
    pedido = _request(REMOTE_ADDR="192.0.2.1", HTTP_X_FORWARDED_FOR="198.51.100.8")
    with override_settings(PORTAL_ATRAS_DE_PROXY=False):
        assert origem_confiavel(pedido) == "192.0.2.1"


def test_proxy_que_sobrescreve_entrega_a_origem_do_cliente():
    pedido = _request(REMOTE_ADDR="192.0.2.1", HTTP_X_FORWARDED_FOR="198.51.100.8")
    with override_settings(PORTAL_ATRAS_DE_PROXY=True):
        assert origem_confiavel(pedido) == "198.51.100.8"


def test_proxy_que_acrescenta_nao_deixa_o_cliente_escolher_a_origem():
    """Revisão do #601: o valor forjado fica à esquerda, e a origem é a que o proxy escreveu."""
    with override_settings(PORTAL_ATRAS_DE_PROXY=True):
        origens = {
            origem_confiavel(
                _request(
                    REMOTE_ADDR="192.0.2.1",
                    HTTP_X_FORWARDED_FOR=f"203.0.113.{indice}, 198.51.100.8",
                )
            )
            for indice in range(30)
        }
    assert origens == {"198.51.100.8"}


def test_origem_ausente_permanece_ausente():
    with override_settings(PORTAL_ATRAS_DE_PROXY=False):
        assert origem_confiavel(_request()) == ""
