"""Do arquivo à publicação (183; FR-8541, FR-8560; SC-2969; Constituição, princípio VI).

A importação entrega um rascunho, e não um Edital pronto. O que o contrato deixa de fora de
propósito — marco classificatório e forma da convocação (D-002) — se completa pela composição, e o
resto do ciclo é o de sempre: submeter, homologar, publicar. Este caso prova que nada do que a
importação grava precisa de caminho próprio depois dela.
"""

from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from processo_seletivo.editais.domain.reaproveitamento import payload_do_conteudo
from processo_seletivo.editais.domain.validation import blocking_findings, validate_for_publication
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.application.selectors import effective_version
from tests.fixtures.edital import actor_headers, identidade_do_marco, marco_minimo
from tests.fixtures.publicacao import _gravar_rascunho, levar_a_publicacao
from tests.importacao.conftest import importar
from tests.unit.editais.importacao.base import arquivo_minimo, documento, em_bytes, etapa

# O que se prova aqui não é como a pessoa convocada atende (217): a falta da resposta é perdoada.
pytestmark = [
    pytest.mark.django_db,
    pytest.mark.usefixtures("em_dezembro_de_2026", "de_antes_da_217"),
]
ZONA = ZoneInfo("America/Sao_Paulo")


def _arquivo():
    doc = arquivo_minimo()
    doc["etapas"] = [
        etapa(
            forma="decisoria",
            eliminatoria=True,
            classificatoria=False,
            rotulos={"favoravel": "Deferido", "desfavoravel": "Indeferido"},
        )
    ]
    doc["documentos"] = [documento()]
    return doc


def test_o_edital_importado_chega_a_publicacao(api_client, edital_vazio, elaborador):
    editado, _ = importar(edital_vazio, elaborador, em_bytes(_arquivo()))

    # O que falta é exatamente o que o contrato não traz — e nada além.
    achados = validate_for_publication(edital_snapshot(editado), agora=timezone.now())
    faltas = {a.code for a in blocking_findings(achados)}
    assert faltas == {"profile_without_milestone", "profile_cuts_without_call_form"}

    payload = payload_do_conteudo(edital_snapshot(editado))
    perfil = payload["profiles"][0]
    perfil["classificationMilestones"] = [marco_minimo(identidade_do_marco(perfil["id"]))]
    perfil["callForm"] = "PUBLICATION"
    _gravar_rascunho(
        api_client,
        Edital.objects.get(pk=editado.pk),
        payload,
        actor_headers(
            "bruno.elaborador",
            ["edital:elaborar", "edital:submeter"],
            key="completar-importado-183",
        ),
    )

    publicado = levar_a_publicacao(
        api_client,
        Edital.objects.get(pk=editado.pk),
        regravar_rascunho=False,
        chave="publicar-importado-183",
    )

    assert publicado.status == Edital.Status.PUBLICADO
    vigente = effective_version(edital_id=publicado.id).content
    [perfil_publicado] = vigente["profiles"]
    assert perfil_publicado["immediateVacancies"] == 20
    assert perfil_publicado["reserveType"] == "NONE"
    [evento] = vigente["schedule"]
    inicio = parse_datetime(evento["startAt"]).astimezone(ZONA)
    assert (inicio.date().isoformat(), inicio.strftime("%H:%M")) == ("2027-03-01", "08:00")
    [etapa_publicada] = vigente["stages"]
    assert etapa_publicada["rotuloFavoravel"] == "Deferido"
    assert [d["name"] for d in vigente["documentRequirements"]] == ["Documento de identidade"]
