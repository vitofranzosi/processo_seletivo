"""A `editais/0036` converte o vínculo escolhido à mão, e não o apaga (185, D-005, FR-8714).

A `0035` guardava na Etapa um JSON com os quatro Eventos; a `0036` troca o JSON pela marca no
Evento. Volta-se à `0035` com um rascunho que declarava Sim, escreve-se o JSON como a versão
anterior do PR o gravava, e reaplica-se: o rascunho continua gravável, com os Eventos marcados — ou
volta a Não, quando o JSON não fechava os quatro papéis.
"""

from datetime import timedelta

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from processo_seletivo.editais.models.cronograma import Cronograma, EventoCronograma
from processo_seletivo.editais.models.etapas import EtapaAvaliacao
from processo_seletivo.processos.models import Edital

pytestmark = [pytest.mark.integration]

ANTES = ("editais", "0035_publicacao_propria_da_etapa")
CHAVES = ("convocacao", "preliminar", "recurso", "definitiva")


def _rascunho_com_eventos(api_client, manager_headers, process_payload):
    api_client.post("/api/v1/admin/processos", process_payload, format="json", **manager_headers)
    edital = Edital.objects.get()
    cronograma = Cronograma.objects.create(edital=edital)
    inicio = timezone.now()
    eventos = [
        EventoCronograma.objects.create(
            cronograma=cronograma,
            type="OUTRO",
            description=chave,
            start_at=inicio + timedelta(days=ordem),
            order=ordem,
        )
        for ordem, chave in enumerate(CHAVES, 1)
    ]
    etapa = EtapaAvaliacao.objects.create(
        edital=edital, name="Verificação PPI", order=1, forma="DECISORIA", alcance=["PPI"]
    )
    return etapa, eventos


def _voltar_e_reaplicar(etapa, json_da_0035):
    executor = MigrationExecutor(connection)
    executor.migrate([ANTES])
    antigas = executor.loader.project_state([ANTES]).apps
    antigas.get_model("editais", "EtapaAvaliacao").objects.filter(pk=etapa.pk).update(
        publica_resultado_proprio=True, cronograma_do_resultado=json_da_0035
    )
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_o_json_completo_vira_a_marca_dos_quatro_eventos(
    api_client, manager_headers, process_payload
):
    etapa, eventos = _rascunho_com_eventos(api_client, manager_headers, process_payload)

    _voltar_e_reaplicar(
        etapa, {chave: str(evento.pk) for chave, evento in zip(CHAVES, eventos, strict=True)}
    )

    etapa.refresh_from_db()
    assert etapa.publica_resultado_proprio is True
    assert {
        evento.description: (evento.etapa_do_resultado_id, evento.papel_no_resultado)
        for evento in EventoCronograma.objects.all()
    } == {
        "convocacao": (etapa.pk, "CONVOCACAO"),
        "preliminar": (etapa.pk, "PRELIMINAR"),
        "recurso": (etapa.pk, "RECURSO"),
        "definitiva": (etapa.pk, "DEFINITIVA"),
    }


@pytest.mark.django_db(transaction=True)
def test_o_json_incompleto_volta_a_etapa_para_nao(api_client, manager_headers, process_payload):
    """Sem os quatro papéis, a Etapa não fica com Sim e sem Eventos, que travaria o rascunho."""
    etapa, eventos = _rascunho_com_eventos(api_client, manager_headers, process_payload)

    _voltar_e_reaplicar(etapa, {"convocacao": str(eventos[0].pk), "recurso": str(eventos[2].pk)})

    etapa.refresh_from_db()
    assert etapa.publica_resultado_proprio is False
    assert not EventoCronograma.objects.filter(etapa_do_resultado__isnull=False).exists()
