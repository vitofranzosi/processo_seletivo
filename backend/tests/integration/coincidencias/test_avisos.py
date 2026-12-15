from datetime import timedelta

import pytest
from django.core import mail
from django.utils import timezone

from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.models import TentativaDeEnvio
from processo_seletivo.coincidencias.application.avisos import SOLICITACAO, preparar, reenviar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def test_preparo_e_repeticao_nao_duplicam_aviso_ou_destinatario(caso_de_cpf_da_maria):
    caso = caso_de_cpf_da_maria.caso
    primeiro = preparar(
        caso=caso,
        evento=SOLICITACAO,
        solicitado_por="sistema:teste",
        solicitado_em=timezone.now(),
    )
    repetido = preparar(
        caso=caso,
        evento=SOLICITACAO,
        solicitado_por="sistema:teste",
        solicitado_em=timezone.now(),
    )

    assert repetido.pk == primeiro.pk
    assert primeiro.origem == nomes.COINCIDENCIA
    # Um destinatário por identidade do caso, e nenhum repetido.
    assert set(primeiro.destinatarios.values_list("endereco", flat=True)) == {
        caso_de_cpf_da_maria.inscricao.email,
        caso_de_cpf_da_maria.outra.email,
    }
    assert primeiro.destinatarios.count() == 2


def test_despacho_da_origem_coincidencia_usa_a_rotina_comum(caso_de_cpf_da_maria):
    aviso = preparar(
        caso=caso_de_cpf_da_maria.caso,
        evento=SOLICITACAO,
        solicitado_por="sistema:teste",
        solicitado_em=timezone.now(),
    )

    resumo = despachar()

    assert resumo.tentadas == 2
    assert TentativaDeEnvio.objects.filter(destinatario__aviso=aviso).exists()
    assert len(mail.outbox) == 2
    assert all(caso_de_cpf_da_maria.caso.cpf_normalizado not in item.body for item in mail.outbox)


def test_reenvio_expirado_e_idempotente(caso_de_cpf_da_maria, settings, gestor):
    settings.AVISOS_JANELA_DE_DESPACHO_HORAS = 1
    antigo = preparar(
        caso=caso_de_cpf_da_maria.caso,
        evento=SOLICITACAO,
        solicitado_por="sistema:teste",
        solicitado_em=timezone.now() - timedelta(hours=2),
    )
    agora = timezone.now()
    primeiro = reenviar(
        ator=gestor,
        aviso=antigo,
        solicitado_em=agora,
        justificativa="Falha de entrega conferida.",
        idempotency_key="reenvio-180",
    )
    segundo = reenviar(
        ator=gestor,
        aviso=antigo,
        solicitado_em=agora,
        justificativa="Falha de entrega conferida.",
        idempotency_key="reenvio-180",
    )

    assert primeiro.pk == segundo.pk
    assert primeiro.aviso_anterior_id == antigo.pk
