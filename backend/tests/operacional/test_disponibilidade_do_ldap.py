import pytest

from processo_seletivo.seguranca.provedores import ldap_ifes

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("caminho", ["/health", "/readiness"])
def test_endpoints_operacionais_nao_abrem_conexao_ldap(
    client, monkeypatch, raiz_de_arquivos, caminho
):
    def proibido():
        raise AssertionError("endpoint operacional tentou carregar o cliente LDAP")

    monkeypatch.setattr(ldap_ifes, "_biblioteca", proibido)
    resposta = client.get(caminho)
    assert resposta.status_code == 200


def test_gestao_sem_metodo_admitido_permanece_indisponivel(client, settings):
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = ""
    settings.INTERFACE_SELETOR_IDENTIDADE = False
    resposta = client.get("/gestao/identificar")
    assert resposta.status_code == 503
    assert b"ambiente de demonstra" not in resposta.content.lower()
