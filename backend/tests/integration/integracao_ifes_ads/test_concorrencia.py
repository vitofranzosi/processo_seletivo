"""Uma execução por vez (210, FR-11402): a segunda sai sem tocar em nada e sem alertar.

A trava é consultiva e de sessão; quem a segura aqui é uma conexão de fora da do Django, como a de
outro timer disparado por cima do primeiro.
"""

import psycopg
import pytest
from django.db import connection

from processo_seletivo.integracao_ifes_ads.application import descoberta
from processo_seletivo.integracao_ifes_ads.application.envio import TRAVA_DO_ENVIO, enviar_eventos
from processo_seletivo.integracao_ifes_ads.models import EventoDeConversao, TentativaDeEntrega

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


@pytest.fixture
def postgresql():
    if connection.vendor != "postgresql":
        pytest.skip("trava consultiva só no PostgreSQL")


def outra_conexao():
    dados = connection.get_connection_params()
    dados.pop("cursor_factory", None)
    dados.pop("context", None)
    return psycopg.connect(**dados, autocommit=True)


def livre():
    with outra_conexao() as conexao:
        obtida = conexao.execute("SELECT pg_try_advisory_lock(%s)", [TRAVA_DO_ENVIO]).fetchone()[0]
        if obtida:
            conexao.execute("SELECT pg_advisory_unlock(%s)", [TRAVA_DO_ENVIO])
    return obtida


def test_com_outra_execucao_em_curso_a_segunda_sai_sem_tocar_em_nada(postgresql, ligada, enviada):
    with outra_conexao() as primeira:
        primeira.execute("SELECT pg_advisory_lock(%s)", [TRAVA_DO_ENVIO])

        resumo = enviar_eventos()

        assert resumo.ocupada
        assert not resumo.alertas, "execução ocupada não é falha"
        assert resumo.descobertos == 0
        assert not EventoDeConversao.objects.exists()
        assert not TentativaDeEntrega.objects.exists()
        assert ligada.recebidos == []
        # Solta antes de fechar: a trava de sessão só cai quando o processo do servidor termina, um
        # instante depois de o cliente fechar, e a execução seguinte ainda a encontrava ocupada.
        primeira.execute("SELECT pg_advisory_unlock(%s)", [TRAVA_DO_ENVIO])

    resumo = enviar_eventos()

    assert not resumo.ocupada
    assert resumo.tentadas >= 1
    assert ligada.recebidos


def test_a_execucao_solta_a_trava_ao_terminar_e_ao_quebrar(
    postgresql, ligada, enviada, monkeypatch
):
    enviar_eventos()
    assert livre()

    def quebrar(**_):
        raise RuntimeError("falha no meio da execução")

    monkeypatch.setattr(descoberta, "descobrir", quebrar)
    with pytest.raises(RuntimeError):
        enviar_eventos()

    assert livre(), "a trava não pode ficar presa até a conexão cair"
