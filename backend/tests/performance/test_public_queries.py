"""T092 — custo e escalabilidade das consultas públicas.

Estes testes medem **custo de consulta**, não o SLO de produção. Contagem de queries é
determinística e detecta a degradação que importa — o custo crescer com o histórico — enquanto
tempo de parede em suíte de teste é ruidoso e depende da máquina. Os limites de tempo aqui são
generosos e servem como rede de segurança contra regressão catastrófica.

O SLO institucional do plan.md — p95 até 2 s nas consultas públicas e pico de 500 consultas por
segundo — exige carga distribuída contra um serviço implantado e **não** é verificado aqui. O
harness para medi-lo está em `scripts/carga_publica.py`.
"""

from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from processo_seletivo.publicacoes.models import Publicacao
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from tests.fixtures.edital import caminho_perfil, complete_draft, mudanca_de_vagas
from tests.fixtures.publicacao import publish_original, retify
from tests.fixtures.tempo import mais_rapida

VACANCIES = caminho_perfil("immediateVacancies")
# Teto por consulta pública. Vale como guarda de regressão, não como SLO.
BUDGET_SECONDS = 1.0


def replace(valor, seed=0):
    """O par que alterar as vagas exige (027, FR-335) — o total e a linha da ampla concorrência."""
    return mudanca_de_vagas(valor, seed=seed)


def outro_processo(process_payload, sufixo):
    """Identificação institucional e número de Edital próprios, por causa das constraints."""
    return {
        **process_payload,
        "institutionalCode": f"PS-CARGA-{sufixo}",
        "firstEdital": {**process_payload["firstEdital"], "number": f"9{sufixo}"},
    }


def edital_com_retificacoes(api_client, manager_headers, process_payload, quantidade, seed=0):
    edital = publish_original(
        api_client, manager_headers, process_payload, draft=complete_draft(seed)
    )
    for indice in range(1, quantidade + 1):
        retify(api_client, edital, replace(100 + indice, seed), suffix=f"c{seed}{indice}")
    return edital


def queries_de(api_client, url, params=None):
    with CaptureQueriesContext(connection) as capturadas:
        resposta = api_client.get(url, params or {})
    assert resposta.status_code == 200, resposta.content
    return len(capturadas.captured_queries), resposta


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_effective_version_cost_does_not_grow_with_the_history(
    api_client, manager_headers, process_payload
):
    """A consulta mais quente do sistema precisa ser O(1) em número de Retificações."""
    curto = edital_com_retificacoes(api_client, manager_headers, process_payload, 3)
    barato, _ = queries_de(api_client, f"/api/v1/public/editais/{curto.id}/versao-vigente")

    longo = edital_com_retificacoes(
        api_client,
        {**manager_headers, "HTTP_IDEMPOTENCY_KEY": "carga-key-000000002"},
        outro_processo(process_payload, "02"),
        20,
        seed=2,
    )
    caro, _ = queries_de(api_client, f"/api/v1/public/editais/{longo.id}/versao-vigente")

    assert barato == caro, (
        f"custo cresceu com o histórico: {barato} consultas com 3 Retificações, "
        f"{caro} com 20 — a versão consolidada é materializada e deve custar o mesmo"
    )


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_history_cost_does_not_grow_with_the_history(api_client, manager_headers, process_payload):
    """Sem prefetch da proveniência, cada versão vira uma consulta e o histórico degrada."""
    curto = edital_com_retificacoes(api_client, manager_headers, process_payload, 3)
    barato, _ = queries_de(
        api_client, f"/api/v1/public/editais/{curto.id}/historico", {"limit": 100}
    )

    longo = edital_com_retificacoes(
        api_client,
        {**manager_headers, "HTTP_IDEMPOTENCY_KEY": "carga-key-000000003"},
        outro_processo(process_payload, "03"),
        20,
        seed=3,
    )
    caro, resposta = queries_de(
        api_client, f"/api/v1/public/editais/{longo.id}/historico", {"limit": 100}
    )

    # 21 Publicações (original + 20) + 20 Retificações + 21 versões consolidadas.
    assert len(resposta.json()["items"]) == 62
    assert barato == caro, (
        f"custo cresceu com o histórico: {barato} consultas com 3 Retificações, {caro} com 20"
    )


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_immutable_resources_cost_a_bounded_number_of_queries(
    api_client, manager_headers, process_payload
):
    edital = edital_com_retificacoes(api_client, manager_headers, process_payload, 5)
    publicacao = Publicacao.objects.filter(edital=edital).first()
    versao = VersaoConsolidada.objects.filter(edital=edital).first()

    for url, teto in (
        (f"/api/v1/public/publicacoes/{publicacao.id}", 1),
        (f"/api/v1/public/versoes/{versao.id}", 2),
        (f"/api/v1/public/publicacoes/{publicacao.id}/documento", 1),
    ):
        quantidade, _ = queries_de(api_client, url)
        assert quantidade <= teto, f"{url} custou {quantidade} consultas, esperado até {teto}"


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_history_page_cost_is_independent_of_the_requested_page_size(
    api_client, manager_headers, process_payload
):
    edital = edital_com_retificacoes(api_client, manager_headers, process_payload, 20)
    pequena, _ = queries_de(
        api_client, f"/api/v1/public/editais/{edital.id}/historico", {"limit": 1}
    )
    grande, _ = queries_de(
        api_client, f"/api/v1/public/editais/{edital.id}/historico", {"limit": 100}
    )
    assert pequena == grande


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_sc005_recovers_current_and_any_historical_version_within_budget(
    api_client, manager_headers, process_payload
):
    """SC-005: até 20 Retificações, versão vigente e qualquer histórica em até 10 s por consulta."""
    edital = edital_com_retificacoes(api_client, manager_headers, process_payload, 20)
    fronteiras = list(
        VersaoConsolidada.objects.filter(edital=edital).values_list("valid_from", flat=True)
    )
    assert len(fronteiras) == 21

    tempos = []
    url = f"/api/v1/public/editais/{edital.id}/versao-vigente"
    for instante in [None, *fronteiras]:
        params = {} if instante is None else {"em": instante.isoformat()}
        respostas = []
        durou, _ = mais_rapida(
            lambda p=params, r=respostas: r.append(api_client.get(url, p)), teto=BUDGET_SECONDS
        )
        tempos.append(durou)
        for resposta in respostas:
            assert resposta.status_code == 200
            assert resposta.json()["appliedPublications"] is not None

    assert max(tempos) < BUDGET_SECONDS, (
        f"consulta mais lenta levou {max(tempos):.3f}s, acima do teto de regressão "
        f"de {BUDGET_SECONDS}s (o limite de SC-005 é 10 s)"
    )


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_temporal_query_cost_is_the_same_at_every_boundary(
    api_client, manager_headers, process_payload
):
    """Consultar o passado remoto não pode custar mais que consultar o presente."""
    edital = edital_com_retificacoes(api_client, manager_headers, process_payload, 20)
    fronteiras = sorted(
        VersaoConsolidada.objects.filter(edital=edital).values_list("valid_from", flat=True)
    )
    url = f"/api/v1/public/editais/{edital.id}/versao-vigente"

    custos = {
        queries_de(api_client, url, {"em": instante.isoformat()})[0]
        for instante in (fronteiras[0], fronteiras[len(fronteiras) // 2], fronteiras[-1])
    }
    assert len(custos) == 1, f"custo variou por instante consultado: {custos}"


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_public_queries_stay_correct_under_concurrent_readers(
    api_client, manager_headers, process_payload
):
    """Leitores concorrentes não podem observar versão parcial nem conteúdo trocado."""
    import threading

    from rest_framework.test import APIClient

    from tests.conftest import encerrar_conexoes_da_thread

    edital = edital_com_retificacoes(api_client, manager_headers, process_payload, 5)
    esperado = api_client.get(f"/api/v1/public/editais/{edital.id}/versao-vigente").json()
    resultados = []
    barreira = threading.Barrier(8, timeout=20)

    def consultar():
        try:
            cliente = APIClient()
            barreira.wait()
            resposta = cliente.get(f"/api/v1/public/editais/{edital.id}/versao-vigente")
            resultados.append((resposta.status_code, resposta.json()["contentHash"]))
        except Exception as exc:  # noqa: BLE001 — avaliado no corpo do teste
            resultados.append(exc)
        finally:
            encerrar_conexoes_da_thread()

    threads = [threading.Thread(target=consultar) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert resultados == [(200, esperado["contentHash"])] * 8, resultados


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_future_versions_are_not_scanned_by_the_current_query(
    api_client, manager_headers, process_payload
):
    """Vigências futuras não podem encarecer nem contaminar a consulta do presente."""
    edital = publish_original(api_client, manager_headers, process_payload)
    antes, _ = queries_de(api_client, f"/api/v1/public/editais/{edital.id}/versao-vigente")

    for indice in range(1, 11):
        vigencia = timezone.now() + timedelta(days=30 * indice)
        retify(
            api_client,
            edital,
            replace(200 + indice),
            effective_at=vigencia.isoformat(),
            suffix=f"f{indice}",
        )

    depois, resposta = queries_de(api_client, f"/api/v1/public/editais/{edital.id}/versao-vigente")
    assert antes == depois
    assert resposta.json()["content"]["profiles"][0]["immediateVacancies"] == 1


TABELAS_DO_HISTORICO = (
    "publicacoes_publicacao",
    "publicacoes_retificacao",
    "publicacoes_versaoconsolidada",
)


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_history_page_reads_a_bounded_number_of_rows(api_client, manager_headers, process_payload):
    """FR-024 da 003: a página não pode ser recortada de tudo o que existe.

    O número de consultas já era constante, e por isso o teste anterior não via o problema: as
    três fontes vinham inteiras para a memória, eram concatenadas, ordenadas em Python e só
    então fatiadas. Uma consulta, volume O(histórico). Agora cada fonte ordena e corta no banco.
    """
    edital = edital_com_retificacoes(api_client, manager_headers, process_payload, 15)

    with CaptureQueriesContext(connection) as capturadas:
        resposta = api_client.get(f"/api/v1/public/editais/{edital.id}/historico", {"limit": 2})
    assert resposta.status_code == 200, resposta.content
    assert len(resposta.json()["items"]) == 2

    varreduras = [
        consulta["sql"]
        for consulta in capturadas.captured_queries
        if any(f'FROM "{tabela}"' in consulta["sql"] for tabela in TABELAS_DO_HISTORICO)
        and "LIMIT" not in consulta["sql"]
        # As consultas de prefetch são limitadas pelas linhas já buscadas, não por LIMIT.
        and " IN (" not in consulta["sql"]
    ]
    assert not varreduras, "consulta sem limite sobre o histórico: " + "; ".join(varreduras)


@pytest.mark.django_db(transaction=True)
@pytest.mark.performance
def test_paginating_one_by_one_covers_the_history_without_gap_or_repetition(
    api_client, manager_headers, process_payload
):
    """O cursor atravessa três fontes ordenadas em separado — é onde um erro some ou duplica.

    Percorrer de um em um e comparar com a página única é o que prova que o corte no banco não
    alterou a ordem global nem perdeu o empate entre fontes no mesmo instante.
    """
    edital = edital_com_retificacoes(api_client, manager_headers, process_payload, 6)
    url = f"/api/v1/public/editais/{edital.id}/historico"

    inteiro = api_client.get(url, {"limit": 100}).json()["items"]

    paginado, cursor, paginas = [], None, 0
    while True:
        params = {"limit": 1}
        if cursor:
            params["cursor"] = cursor
        pagina = api_client.get(url, params).json()
        paginado += pagina["items"]
        paginas += 1
        cursor = pagina.get("nextCursor")
        if not cursor:
            break
        assert paginas <= len(inteiro) + 1, "a paginação não terminou"

    assert paginado == inteiro
    assert len({(item["kind"], item["id"]) for item in paginado}) == len(inteiro)
