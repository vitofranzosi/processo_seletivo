"""O C24 e o C25: a entrega pessoal e o nada a fazer (217, FR-12082)."""

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.application.resposta import resposta_da
from processo_seletivo.convocacao.domain import forma_de_atender as dominio
from processo_seletivo.convocacao.domain import resposta as respostas
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.portal import atendimento
from processo_seletivo.treinamento.models import CenarioDeTreinamento
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.divulgacao import entrar_como_titular
from tests.fixtures.treinamento import carregar
from tests.interface.test_portal_atendimento import texto

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


def convocacoes(codigo):
    saida = carregar(codigo, autoridade=str(AUTORIDADE_DA_SUITE))
    assert f"{codigo}  CRIADO" in saida, saida
    processo = CenarioDeTreinamento.objects.get(codigo=codigo).processo
    return list(
        Convocacao.objects.filter(edital__processo=processo)
        .select_related("inscricao")
        .order_by("criado_em")
    )


def pagina(client, convocacao):
    entrar_como_titular(client, convocacao.inscricao)
    return texto(
        client.get(reverse("portal:convocacao", args=[convocacao.inscricao_id])).content.decode()
    )


def test_c24_tem_uma_pessoa_em_cada_ponto_da_entrega(client, treinamento):
    sem_registro, recebida, com_pendencia = convocacoes("C24")
    assert dominio.ENTREGAR in pagina(client, sem_registro)
    assert "Secretaria Acadêmica (treinamento)" in pagina(client, sem_registro)
    assert atendimento.NAO_FALTA_NADA_SEU in pagina(client, recebida)
    levar = pagina(client, com_pendencia)
    assert atendimento.LEVAR_O_QUE_FALTA in levar and "traga um recente" in levar
    assert [resposta_da(c).situacao for c in (sem_registro, recebida, com_pendencia)] == [
        respostas.INDETERMINADA,
        respostas.ATENDIDA,
        respostas.ENVIOU,
    ]


def test_c25_nao_pede_nada_a_ninguem(client, treinamento):
    for convocacao in convocacoes("C25"):
        lida = pagina(client, convocacao)
        assert "Você não precisa fazer nada" in lida, lida
