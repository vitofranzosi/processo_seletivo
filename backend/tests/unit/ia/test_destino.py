"""Para onde o GPS pode mandar pergunta e chave (252, FR-15604, FR-15605)."""

import pytest

from processo_seletivo.ia.domain import destino


@pytest.mark.parametrize(
    ("digitado", "normal"),
    [
        ("https://ia.ifes.edu.br", "https://ia.ifes.edu.br"),
        ("  https://IA.ifes.edu.br/v1/ ", "https://ia.ifes.edu.br"),
        (
            "https://ia.cefor.ifes.edu.br:4000/litellm/v1",
            "https://ia.cefor.ifes.edu.br:4000/litellm",
        ),
    ],
)
def test_o_endereco_do_ifes_passa_e_perde_o_v1(digitado, normal):
    assert destino.normalizar(digitado) == normal


@pytest.mark.parametrize(
    "digitado",
    [
        "",
        "ia.ifes.edu.br",
        "http://ia.ifes.edu.br",
        "https://ia.exemplo.com",
        "https://falsoifes.edu.br",
        "https://ifes.edu.br.exemplo.com",
        "https://ia.ifes.edu.br@exemplo.com",
        "https://usuario:senha@ia.ifes.edu.br",
        "https://ia.ifes.edu.br/?chave=x",
        "https://ia.ifes.edu.br/#x",
        "https://ia.ifes.edu.br:porta",
        "file:///etc/passwd",
        "https://127.0.0.1",
        "https://[::1",
        "https://ia..ifes.edu.br",
        "https://.ifes.edu.br",
        f"https://{'a' * 64}.ifes.edu.br",
        "https://ia.ifes.edu.br/serviço",
    ],
)
def test_o_resto_e_recusado(digitado):
    with pytest.raises(destino.DestinoRecusado):
        destino.normalizar(digitado)


def test_a_implantacao_autoriza_um_nome_so_com_https(settings):
    settings.IA_DESTINOS_AUTORIZADOS = ("ia.parceiro.gov.br",)
    assert destino.normalizar("https://ia.parceiro.gov.br/v1") == "https://ia.parceiro.gov.br"
    with pytest.raises(destino.DestinoRecusado):
        destino.normalizar("http://ia.parceiro.gov.br")


def test_http_so_por_extenso_e_nunca_em_producao(settings):
    settings.IA_DESTINOS_AUTORIZADOS = ("http://127.0.0.1:9100",)
    assert destino.normalizar("http://127.0.0.1:9100") == "http://127.0.0.1:9100"
    with pytest.raises(destino.DestinoRecusado):
        destino.normalizar("http://127.0.0.1:9101")
    settings.AMBIENTE_DE_PRODUCAO = True
    with pytest.raises(destino.DestinoRecusado):
        destino.normalizar("http://127.0.0.1:9100")
