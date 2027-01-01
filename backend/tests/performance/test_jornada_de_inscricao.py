"""A leitura da jornada de inscrição não cresce em consultas com o Edital (266, SC-10003).

Tempo não se mede aqui, porque oscila sob carga: as medidas estão em
`specs/266-jornada-de-inscricao/estado.md`, com o roteiro que as produz.
"""

import uuid
from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.jornada_de_inscricao.fechamento import fechar_as_paradas
from processo_seletivo.jornada_de_inscricao.leitura import numeros
from processo_seletivo.jornada_de_inscricao.models import JornadaDeInscricao
from tests.fixtures.candidato import PERFIL_DOCENTE

pytestmark = [pytest.mark.django_db, pytest.mark.performance]


def acrescentar(edital, quantas):
    agora = timezone.now() - timedelta(days=40)
    comum = {
        "edital": edital,
        "clicou_em": agora,
        "movimento_em": agora,
        "perfil_id": PERFIL_DOCENTE,
    }
    for _ in range(quantas):
        conta = f"cand:{uuid.uuid4().hex}"
        Inscricao.objects.create(
            identity_subject=conta, edital=edital, profile_id=PERFIL_DOCENTE, created_at=agora
        )
        JornadaDeInscricao.objects.create(pessoa=conta, **comum)
        pedido = DesafioDeAcesso.objects.create(
            email_canonico=f"{conta}@exemplo.test",
            finalidade="ENTRAR",
            expira_em=agora,
            criado_em=agora,
        )
        JornadaDeInscricao.objects.create(pedido_id=pedido.pk, email_em=agora, **comum)


def consultas(funcao):
    with CaptureQueriesContext(connection) as capturadas:
        funcao()
    return len(capturadas.captured_queries)


def test_ler_e_fechar_custam_o_mesmo_em_consultas(selecao):
    acrescentar(selecao, 5)
    ler_poucas = consultas(lambda: numeros(selecao.pk))
    acrescentar(selecao, 60)
    assert consultas(lambda: numeros(selecao.pk)) == ler_poucas == 6
    assert numeros(selecao.pk).chegaram == (130, 130, 65, 65, 65, 0)
    # Uma por passo, qualquer que seja a quantidade de jornadas: 65 fechadas de uma vez.
    assert consultas(fechar_as_paradas) <= 16
    assert numeros(selecao.pk).chegaram == (130, 130, 65, 65, 65, 0)
