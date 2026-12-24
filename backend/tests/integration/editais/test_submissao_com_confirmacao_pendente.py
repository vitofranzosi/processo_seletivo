"""A decisão de modelo sem resposta impede a submissão, e só ela (199, FR-10143, FR-10119).

A regra nova desta feature, e a única: o rascunho grava sem a resposta (`Q-COMP-1`), a submissão
recusa. A conferência da publicação não a conhece — é o contexto do rascunho, e não o conteúdo, que
ela lê —, e por isso o mesmo rascunho, com a decisão confirmada, submete.
"""

import pytest

from processo_seletivo.editais.domain.modelos_de_etapa import DECISAO_A_CONFIRMAR
from processo_seletivo.editais.domain.validation import validate_for_publication
from processo_seletivo.editais.models import ContextoDosModelosDeEtapa
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from tests.fixtures.edital import actor_headers, complete_draft

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ETAPA = "aaaaaaaa-0000-4000-8000-000000199301"
PREPARADOR = ["edital:elaborar", "edital:submeter"]


@pytest.fixture
def edital(api_client, manager_headers, process_payload):
    api_client.post("/api/v1/admin/processos", process_payload, format="json", **manager_headers)
    edital = Edital.objects.get()
    draft = complete_draft()
    draft["stages"] = [
        {
            "id": ETAPA,
            "name": "Entrevista",
            "order": 1,
            "forma": "PONTUADA",
            "classificatory": True,
            "eliminatory": False,
            "maximumScore": "100.0000",
        }
    ]
    gravado = api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        draft,
        format="json",
        **{
            **actor_headers("preparador", PREPARADOR, key="modelo-199-rascunho"),
            "HTTP_IF_MATCH": f'"{edital.revision}"',
        },
    )
    assert gravado.status_code < 400, gravado.content
    edital.refresh_from_db()
    return edital


def _submeter(api_client, edital, chave):
    edital.refresh_from_db()
    return api_client.post(
        f"/api/v1/admin/editais/{edital.id}/submissoes",
        format="json",
        **{
            **actor_headers("preparador", PREPARADOR, key=chave),
            "HTTP_IF_MATCH": f'"{edital.revision}"',
        },
    )


def _contexto(edital, confirmadas):
    ContextoDosModelosDeEtapa.objects.update_or_create(
        edital=edital,
        defaults={"etapas": {ETAPA: {"modelo": "entrevista", "confirmadas": confirmadas}}},
    )


def test_a_decisao_sem_resposta_recusa_a_submissao(api_client, edital):
    _contexto(edital, {})
    resposta = _submeter(api_client, edital, "modelo-199-submeter-1")
    assert resposta.status_code == 422, resposta.content
    assert "Confirme, na Etapa «Entrevista»" in resposta.content.decode()
    edital.refresh_from_db()
    assert edital.status == Edital.Status.EM_ELABORACAO


@pytest.mark.usefixtures("de_antes_da_217")
def test_confirmada_a_mesma_etapa_submete(api_client, edital):
    _contexto(edital, {"eliminatory": "PONTUADA"})
    resposta = _submeter(api_client, edital, "modelo-199-submeter-2")
    assert resposta.status_code < 400, resposta.content
    edital.refresh_from_db()
    assert edital.status == Edital.Status.EM_REVISAO


def test_a_conferencia_da_publicacao_nao_conhece_a_regra(edital):
    """FR-10119: `validate_for_publication` devolve o mesmo com e sem o contexto."""
    sem = validate_for_publication(edital_snapshot(edital))
    _contexto(edital, {})
    com = validate_for_publication(edital_snapshot(edital))
    assert sem == com
    assert DECISAO_A_CONFIRMAR not in {achado.code for achado in com}
