"""A declaração de recurso que nasce pela API: qualquer das duas respostas (209, FR-11313).

Até a `209` este arquivo fixava a guarda da `048` — a janela que nasce **concede**, e "não admite"
era recusado na elaboração. A guarda saiu com a razão dela: o marco que calava aceitava recurso sem
prazo, e hoje é lido como o que nega.

O Edital destes testes é o que a homologação publicou antes da regra: um marco sem resposta, que a
publicação de hoje recusaria. O que se prova é o conserto dele, e que nenhuma Retificação o deixa
calado de novo.
"""

import pytest

from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from tests.fixtures.edital import actor_headers, corte_que_nao_governa, publicando_em_silencio
from tests.fixtures.publicacao import create_retification, publish_original, publish_retification
from tests.fixtures.snapshot import ETAPA, PERFIL, rascunho_com_etapas

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

MARCO = "00000000-0000-0000-0000-000000000641"
JANELA = f"/profiles/id={PERFIL['B']}/classificationMilestones/id={MARCO}/appealWindow"
NAO_ADMITE = {"admits": False, "durationDays": None, "unit": "DIAS_CORRIDOS"}
CONCEDE = {"admits": True, "durationDays": 3, "unit": "DIAS_CORRIDOS"}
TITULO = [{"targetPath": "/title", "operation": "REPLACE", "newValue": "Título corrigido"}]


def rascunho_em_silencio():
    rascunho = rascunho_com_etapas()
    perfil = next(item for item in rascunho["profiles"] if item["id"] == PERFIL["B"])
    perfil["classificationMilestones"] = [
        {
            "cutRule": corte_que_nao_governa(),
            "id": MARCO,
            "code": "FINAL",
            "name": "Classificação final",
            "stages": [ETAPA["A"]],
            "orderProduction": "POR_PONTUACAO",
            "operation": "SOMA_PONDERADA",
            "normalization": "NENHUMA",
            "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
            "tiebreakers": [],
        }
    ]
    return rascunho


@pytest.fixture
def publicado(api_client, manager_headers, process_payload):
    """Um Edital publicado antes da `209`, com um marco que não diz se cabe recurso."""
    with publicando_em_silencio():
        return publish_original(
            api_client, manager_headers, process_payload, draft=rascunho_em_silencio()
        )


def janela_vigente(edital):
    conteudo = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at").content
    perfil = next(item for item in conteudo["profiles"] if item["id"] == PERFIL["B"])
    return perfil["classificationMilestones"][0].get("appealWindow")


def test_a_contraprova_o_marco_publicado_nao_tem_resposta(publicado):
    assert janela_vigente(publicado) is None


def test_o_edital_com_marco_que_cala_nao_publica(api_client, manager_headers, process_payload):
    """A regra que o acervo acima não encontrou (FR-11310): hoje a submissão é recusada."""
    from processo_seletivo.processos.models import Edital

    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    edital = Edital.objects.get(processo_id=criado.json()["id"])
    preparador = actor_headers(
        "preparador", ["edital:elaborar", "edital:submeter"], key="silencio-209-chave-0001"
    )
    gravado = api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        rascunho_em_silencio(),
        format="json",
        **{**preparador, "HTTP_IF_MATCH": f'"{edital.revision}"'},
    )
    assert gravado.status_code == 200, gravado.content
    edital.refresh_from_db()

    submetido = api_client.post(
        f"/api/v1/admin/editais/{edital.id}/submissoes",
        format="json",
        **{**preparador, "HTTP_IF_MATCH": f'"{edital.revision}"'},
    )

    assert submetido.status_code == 422, submetido.content
    corpo = submetido.json()
    assert corpo["code"] == "blocking_findings"
    assert "O marco FINAL, do Perfil" in corpo["detail"]
    assert "não diz se cabe recurso" in corpo["detail"]


@pytest.mark.parametrize("resposta", [NAO_ADMITE, CONCEDE], ids=["nao-cabe", "cabe"])
def test_a_declaracao_nasce_com_qualquer_das_duas_respostas(api_client, publicado, resposta):
    """ "Não admite" era recusado aqui, com "concede prazo de recurso onde não havia"."""
    publish_retification(
        api_client,
        create_retification(
            api_client,
            publicado,
            [{"targetPath": JANELA, "operation": "REPLACE", "newValue": resposta}],
        ),
    )

    assert janela_vigente(publicado) == resposta


def test_a_retificacao_que_nao_declara_o_recurso_do_marco_calado_e_recusada(api_client, publicado):
    """Nenhum ato publica marco que cala (FR-11312): nem o que mexe em outro campo."""
    recusa = create_retification(api_client, publicado, TITULO, suffix="sem-resposta", esperar=422)

    assert recusa["code"] == "blocking_findings"
    assert "O marco FINAL, do Perfil" in recusa["detail"]
    assert "não diz se cabe recurso" in recusa["detail"]
    assert janela_vigente(publicado) is None


def test_declarada_a_resposta_a_retificacao_seguinte_passa(api_client, publicado):
    """O ato seguinte reproduz o que declarou, e não é recusado pelo estado de antes dele."""
    publish_retification(
        api_client,
        create_retification(
            api_client,
            publicado,
            [{"targetPath": JANELA, "operation": "REPLACE", "newValue": NAO_ADMITE}],
            suffix="declara",
        ),
        suffix="declara",
    )

    publish_retification(
        api_client,
        create_retification(api_client, publicado, TITULO, suffix="seguinte"),
        suffix="seguinte",
    )

    assert janela_vigente(publicado) == NAO_ADMITE


def test_a_retificacao_nao_apaga_a_resposta_publicada(api_client, publicado):
    """Retificar não é um jeito de calar: o conteúdo resultante tem de responder (FR-11312)."""
    publish_retification(
        api_client,
        create_retification(
            api_client,
            publicado,
            [{"targetPath": JANELA, "operation": "REPLACE", "newValue": CONCEDE}],
            suffix="concede",
        ),
        suffix="concede",
    )

    apagar = [{"targetPath": JANELA, "operation": "REPLACE", "newValue": None}]
    recusa = create_retification(api_client, publicado, apagar, suffix="apaga", esperar=422)

    assert "não diz se cabe recurso" in recusa["detail"]
    assert janela_vigente(publicado) == CONCEDE
