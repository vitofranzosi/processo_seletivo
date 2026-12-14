import json

import pytest
from django.urls import reverse

from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.models import ReservaDeTentativaInstitucional
from tests.fixtures.provedor_ldap import CAMINHO, ProvedorLDAPControlado

pytestmark = pytest.mark.django_db


def test_credenciais_e_origem_brutas_nao_saem_da_memoria_da_tentativa(client, settings, caplog):
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = CAMINHO
    settings.LDAP_IFES_LIMITE_LOGIN = 5
    settings.LDAP_IFES_LIMITE_ORIGEM = 30
    settings.LDAP_IFES_JANELA_SEGUNDOS = 900
    ProvedorLDAPControlado.limpar()
    login = "login-sentinela-184"
    senha = "senha-sentinela-184"
    origem = "198.51.100.184"
    client.get(reverse("interface:entrar-institucional"))
    state = client.session[identidade.CHAVE_ESTADO_INSTITUCIONAL]["estado"]

    resposta = client.post(
        reverse("interface:entrar-institucional"),
        {"state": state, "login": login, "senha": senha},
        REMOTE_ADDR=origem,
    )

    assert resposta.status_code == 422
    materiais = [
        resposta.content.decode(),
        caplog.text,
        json.dumps(dict(client.session)),
    ]
    reserva = ReservaDeTentativaInstitucional.objects.get()
    materiais.append(reserva.login_resumo + reserva.origem_resumo)
    for material in materiais:
        assert login not in material
        assert senha not in material
        assert origem not in material
