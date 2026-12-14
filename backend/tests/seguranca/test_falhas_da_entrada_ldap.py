import re

import pytest
from django.urls import reverse

from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.models import ReservaDeTentativaInstitucional
from processo_seletivo.seguranca.provedores.ldap_ifes import CategoriaLDAP, ResultadoLDAP
from tests.fixtures.provedor_ldap import CAMINHO, ProvedorLDAPControlado

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def configuracao(settings):
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = CAMINHO
    settings.LDAP_IFES_LIMITE_LOGIN = 5
    settings.LDAP_IFES_LIMITE_ORIGEM = 30
    settings.LDAP_IFES_JANELA_SEGUNDOS = 900
    ProvedorLDAPControlado.limpar()
    yield
    ProvedorLDAPControlado.limpar()


def _tentar(client, categoria):
    ProvedorLDAPControlado.resultado = ResultadoLDAP(categoria)
    client.get(reverse("interface:entrar-institucional"))
    state = client.session[identidade.CHAVE_ESTADO_INSTITUCIONAL]["estado"]
    return client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "conta", "senha": "senha-sentinela"},
    )


@pytest.mark.parametrize(
    "categoria",
    [
        CategoriaLDAP.INDISPONIVEL,
        CategoriaLDAP.CONFIANCA_RECUSADA,
        CategoriaLDAP.CONFIGURACAO_RECUSADA,
    ],
)
def test_falha_tecnica_e_neutra_e_emite_novo_estado(client, categoria):
    resposta = _tentar(client, categoria)
    assert resposta.status_code == 503
    assert b"temporariamente indispon" in resposta.content
    assert b"senha-sentinela" not in resposta.content
    assert identidade.CHAVE_ESTADO_INSTITUCIONAL in client.session
    assert ReservaDeTentativaInstitucional.objects.count() == 1


def test_conta_ausente_e_senha_incorreta_tem_mesma_resposta_externa(client):
    primeira = _tentar(client, CategoriaLDAP.RECUSADA)
    segunda = _tentar(client, CategoriaLDAP.RECUSADA)

    def normalizar(corpo):
        return re.sub(
            rb'name="(?:state|csrfmiddlewaretoken)" value="[^"]+"',
            b'name="TOKEN" value="NOVO"',
            corpo,
        )

    assert (primeira.status_code, normalizar(primeira.content)) == (
        segunda.status_code,
        normalizar(segunda.content),
    )
