import pytest
from django.urls import reverse

from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.autenticacao import IdentidadeAutenticada
from processo_seletivo.seguranca.models import Vinculo
from processo_seletivo.seguranca.provedores.ldap_ifes import CategoriaLDAP, ResultadoLDAP
from tests.fixtures.provedor_ldap import CAMINHO, ProvedorLDAPControlado

pytestmark = pytest.mark.django_db


def test_atributos_do_diretorio_nao_criam_papel_grupo_ou_unidade(client, settings):
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = CAMINHO
    ProvedorLDAPControlado.limpar()
    autenticada = IdentidadeAutenticada(
        "ifes-ad",
        "id-sem-autorizacao",
        "Administradora do diretório",
        "admin@example.test",
    )
    ProvedorLDAPControlado.resultado = ResultadoLDAP(CategoriaLDAP.AUTENTICADA, autenticada)
    client.get(reverse("interface:entrar-institucional"))
    state = client.session[identidade.CHAVE_ESTADO_INSTITUCIONAL]["estado"]

    resposta = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": "admin", "senha": "senha-sentinela"},
    )

    assert resposta.status_code == 302
    assert Vinculo.objects.count() == 0
    assert client.session[identidade.CHAVE_SESSAO]["unidade"] is None
    lista = client.get(reverse("interface:lista"))
    assert lista.status_code == 302
    assert lista["Location"] == reverse("interface:sem-acesso")
