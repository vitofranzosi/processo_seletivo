"""O que a Retificação corrige nos grupos de prioridade, e até quando (204, T028; FR-10806)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.models import VersaoConsolidada
from tests.fixtures.comissao import inscrever
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.grupos import (
    GRUPO_1,
    GRUPO_2,
    GRUPO_3,
    montar,
    publicar_com_grupos,
    rascunho_com_prioridade,
)
from tests.fixtures.publicacao import create_retification, publish_retification

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

VIGENCIA_MARCADA = "priority_groups_change_with_scheduled_effect"
RECUSA = "priority_groups_changed_after_submission"
FRASE = (
    "Há inscrição enviada neste Edital: os grupos podem ter nome e definição corrigidos, mas não "
    "podem ser acrescentados, retirados nem reordenados."
)


@pytest.fixture
def edital(api_client, manager_headers, process_payload):
    return publicar_com_grupos(
        api_client, manager_headers, process_payload, draft=rascunho_com_prioridade()[0]
    )


def _troca(alvo, valor):
    return {"targetPath": alvo, "operation": "REPLACE", "newValue": valor}


ACRESCENTAR = [
    {
        "targetPath": "/priorityGroups/-",
        "operation": "ADD",
        "newValue": {
            "id": "00000000-0000-4000-8000-000000002044",
            "position": 4,
            "name": "Grupo 4",
            "definition": "Os demais.",
        },
    }
]
RETIRAR = [{"targetPath": f"/priorityGroups/id={GRUPO_3}", "operation": "REMOVE"}]
REORDENAR = [
    _troca(f"/priorityGroups/id={GRUPO_1}/position", 2),
    _troca(f"/priorityGroups/id={GRUPO_2}/position", 1),
]
CORRIGIR = [
    _troca(f"/priorityGroups/id={GRUPO_1}/name", "Grupo 1 — Campus ofertante"),
    _troca(f"/priorityGroups/id={GRUPO_1}/definition", "Servidores do campus, ativos."),
]


def _vigentes(edital):
    versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    return sorted(versao.content["priorityGroups"], key=lambda grupo: grupo["position"])


@pytest.mark.parametrize(
    ("mudancas", "esperados"),
    [
        (ACRESCENTAR, 4),
        (RETIRAR, 2),
        (REORDENAR, 3),
        (CORRIGIR, 3),
    ],
    ids=["acrescentar", "retirar", "reordenar", "corrigir"],
)
def test_sem_inscricao_enviada_tudo_se_corrige(api_client, edital, mudancas, esperados):
    publish_retification(api_client, create_retification(api_client, edital, mudancas))
    assert len(_vigentes(edital)) == esperados


def test_o_rascunho_de_inscricao_nao_trava(api_client, edital):
    """Quem ainda não enviou escolhe de novo, entre os grupos que o Edital passou a ter."""
    Inscricao.objects.create(
        edital=edital,
        profile_id=PROFILE_ID,
        created_at=timezone.now(),
        identity_subject="cand:rascunho",
        grupo_id=GRUPO_3,
    )
    publish_retification(api_client, create_retification(api_client, edital, RETIRAR))
    assert len(_vigentes(edital)) == 2


@pytest.mark.parametrize(
    "mudancas", [ACRESCENTAR, RETIRAR, REORDENAR], ids=["acrescentar", "retirar", "reordenar"]
)
def test_com_inscricao_enviada_a_lista_nao_muda(api_client, edital, mudancas):
    inscrever(edital, 1, primeiro=1, grupos={0: GRUPO_1})
    resposta = create_retification(api_client, edital, mudancas, esperar=422)

    assert (resposta["code"], resposta["detail"]) == (RECUSA, FRASE)


@pytest.mark.parametrize(
    "mudancas", [ACRESCENTAR, RETIRAR, REORDENAR], ids=["acrescentar", "retirar", "reordenar"]
)
def test_a_lista_nao_muda_com_vigencia_marcada(api_client, edital, mudancas):
    """No intervalo até a vigência, alguém enviaria a inscrição por um grupo que vai sumir."""
    resposta = create_retification(
        api_client,
        edital,
        mudancas,
        effective_at=(timezone.now() + timedelta(days=5)).isoformat(),
        esperar=422,
    )

    assert resposta["code"] == VIGENCIA_MARCADA


def test_a_etapa_da_comprovacao_nao_muda_com_vigencia_marcada(api_client, edital):
    versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    prova = next(etapa for etapa in versao.content["stages"] if etapa["provesPriorityGroup"])
    resposta = create_retification(
        api_client,
        edital,
        [_troca(f"/stages/id={prova['id']}/provesPriorityGroup", False)],
        effective_at=(timezone.now() + timedelta(days=5)).isoformat(),
        esperar=422,
    )

    assert resposta["code"] == VIGENCIA_MARCADA


def test_nome_e_definicao_aceitam_vigencia_marcada(api_client, edital):
    """A correção do texto não muda o grupo de ninguém."""
    retificacao = create_retification(
        api_client,
        edital,
        CORRIGIR,
        effective_at=(timezone.now() + timedelta(days=5)).isoformat(),
    )
    publish_retification(api_client, retificacao)

    assert _vigentes(edital)[0]["name"] == "Grupo 1 — Campus ofertante"


def test_com_inscricao_enviada_nome_e_definicao_se_corrigem(api_client, edital):
    inscrever(edital, 1, primeiro=1, grupos={0: GRUPO_1})
    publish_retification(api_client, create_retification(api_client, edital, CORRIGIR))

    assert _vigentes(edital)[0]["name"] == "Grupo 1 — Campus ofertante"


def test_a_etapa_da_comprovacao_nao_muda_depois_do_primeiro_resultado(
    gestor, api_client, manager_headers, process_payload
):
    """Desmarcá-la apagaria o efeito dos rebaixamentos já registrados."""
    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        pontuacoes=["80.0000", "70.0000"],
        grupos={0: GRUPO_1, 1: GRUPO_2, 2: GRUPO_3},
    )
    alvo = f"/stages/id={cenario['pontuada']['id']}/provesPriorityGroup"
    resposta = create_retification(
        api_client, cenario["edital"], [_troca(alvo, False)], esperar=422
    )

    assert resposta["code"] == "group_proof_stage_changed_after_result"
