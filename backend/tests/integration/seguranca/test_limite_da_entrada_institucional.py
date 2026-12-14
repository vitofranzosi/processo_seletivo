from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import close_old_connections, connection
from django.test import override_settings
from django.utils import timezone

from processo_seletivo.seguranca.application.tentativas_institucionais import reservar
from processo_seletivo.seguranca.models import ReservaDeTentativaInstitucional

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(connection.vendor != "postgresql", reason="advisory lock exige PostgreSQL"),
]


def test_reserva_concorrente_nunca_ultrapassa_a_cota_por_login():
    largada = Barrier(2)

    def tentar(origem):
        close_old_connections()
        largada.wait()
        try:
            return reservar(login="mesma.conta", origem=origem).aceita
        finally:
            close_old_connections()

    with override_settings(
        LDAP_IFES_LIMITE_LOGIN=1,
        LDAP_IFES_LIMITE_ORIGEM=10,
        LDAP_IFES_JANELA_SEGUNDOS=900,
    ):
        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados = list(executor.map(tentar, ["192.0.2.1", "192.0.2.2"]))

    assert sorted(resultados) == [False, True]
    assert ReservaDeTentativaInstitucional.objects.count() == 1


def test_instante_exato_do_fim_da_janela_libera_nova_reserva():
    inicio = timezone.now()
    with override_settings(
        LDAP_IFES_LIMITE_LOGIN=1,
        LDAP_IFES_LIMITE_ORIGEM=10,
        LDAP_IFES_JANELA_SEGUNDOS=60,
    ):
        assert reservar(login="conta", origem="192.0.2.1", agora=inicio).aceita
        assert reservar(
            login="conta", origem="192.0.2.1", agora=inicio + timedelta(seconds=60)
        ).aceita


def test_banco_guarda_apenas_hmacs_com_contextos_distintos():
    with override_settings(
        LDAP_IFES_LIMITE_LOGIN=2,
        LDAP_IFES_LIMITE_ORIGEM=2,
        LDAP_IFES_JANELA_SEGUNDOS=60,
    ):
        reservar(login="valor-bruto-sentinela", origem="valor-bruto-sentinela")
    linha = ReservaDeTentativaInstitucional.objects.get()
    assert linha.login_resumo != linha.origem_resumo
    assert "valor-bruto-sentinela" not in linha.login_resumo + linha.origem_resumo
