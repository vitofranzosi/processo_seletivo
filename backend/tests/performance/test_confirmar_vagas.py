"""O custo de confirmar vagas em lote (251, SC-8501).

A página é leitura de conjunto, e a contagem de consultas não cresce. O registro grava um aceite por
pessoa, e o que se prende é que cada uma custe o mesmo com poucas e com muitas.

`CONFIRMAR_VAGAS_QUANTAS=1000` mede o tempo com o aviso por e-mail pedido. Nada é enviado:
quem envia é o despacho.
"""

import os
import time
from datetime import timedelta
from uuid import uuid4

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import confirmar_vagas as nucleo
from processo_seletivo.convocacao.models import (
    ApresentacaoDeDocumento,
    ConferenciaDeDocumento,
    DesfechoDaConvocacao,
    ItemDaListaDaConvocacao,
)
from tests.fixtures.atendimento import documentos_na_convocacao, semear_comunicadas
from tests.fixtures.confirmar_vagas import RECORTE
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def edital(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, monkeypatch):
    from processo_seletivo.convocacao.application import selectors

    # As semeadas passam das vagas do cenário: o que se mede é o custo, e não a conta de vagas.
    monkeypatch.setattr(selectors, "pessoas_a_mais", lambda contexto: 0)
    return montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="perf-251",
        documentos=documentos_na_convocacao(2),
    )[0]


def semear_prontas(edital, quantas, *, desde=0):
    convocacoes = semear_comunicadas(
        edital, quantas, desde=desde, vencimento=timezone.now() + timedelta(days=5)
    )
    agora = timezone.now()
    chegadas = ApresentacaoDeDocumento.objects.bulk_create(
        ApresentacaoDeDocumento(
            item=item,
            numero=1,
            arquivo="medicao.pdf",
            nome_original="medicao.pdf",
            tamanho=10,
            content_hash="a" * 64,
            apresentado_por="medicao",
            unidade_de_atuacao="cefor",
            apresentado_em=agora,
        )
        for item in ItemDaListaDaConvocacao.objects.filter(chamada__in=convocacoes)
    )
    ConferenciaDeDocumento.objects.bulk_create(
        ConferenciaDeDocumento(
            item=chegada.item,
            apresentacao=chegada,
            hash_conferido=chegada.content_hash,
            resultado="CONFORME",
            conferido_por="medicao",
            unidade_de_atuacao="cefor",
            conferido_em=agora,
        )
        for chegada in chegadas
    )


def confirmar(edital, gestor, **extra):
    escolhidas = [
        (x["convocacao"].id, x["resumo_do_aceite"])
        for x in nucleo.previa(edital=edital, **RECORTE)["linhas"]
    ]
    return nucleo.confirmar(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        escolhidas=escolhidas,
        incluir_no_prazo=True,
        idempotency_key=uuid4().hex,
        **RECORTE,
        **extra,
    )


def test_a_pagina_nao_cresce_em_consultas(edital, client, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "carlos", ["gestor"])
    url = reverse("interface:confirmar-vagas-em-lote", args=[edital.id, MARCO])

    def consultas():
        with CaptureQueriesContext(connection) as capturadas:
            assert client.get(url).status_code == 200
        return len(capturadas)

    semear_prontas(edital, 5)
    consultas()
    poucas = consultas()
    semear_prontas(edital, 60, desde=5)

    assert consultas() <= poucas + 2


def test_cada_pessoa_custa_o_mesmo(edital, gestor):
    def por_pessoa(quantas, desde):
        semear_prontas(edital, quantas, desde=desde)
        with CaptureQueriesContext(connection) as capturadas:
            assert len(confirmar(edital, gestor)["desfechos"]) == quantas
        return len(capturadas) / quantas

    com_poucas = por_pessoa(5, 0)

    assert por_pessoa(50, 5) <= com_poucas


@pytest.mark.skipif("CONFIRMAR_VAGAS_QUANTAS" not in os.environ, reason="medida sob demanda")
def test_o_tempo_com_o_aviso_pedido(edital, gestor, client, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.AVISOS_AOS_CANDIDATOS = settings.AVISOS_DE_DESFECHO = True
    quantas = int(os.environ["CONFIRMAR_VAGAS_QUANTAS"])
    semear_prontas(edital, quantas)
    identificar(client, "carlos", ["gestor"])

    inicio = time.monotonic()
    pagina = client.get(reverse("interface:confirmar-vagas-em-lote", args=[edital.id, MARCO]))
    abriu = time.monotonic() - inicio
    inicio = time.monotonic()
    declarado = confirmar(
        edital, gestor, avisar=True, endereco_do_portal="https://gps.exemplo/selecoes/"
    )
    gravou = time.monotonic() - inicio

    print(
        f"\n{quantas} pessoas: a página abriu em {abriu:.2f}s ({len(pagina.content) // 1024} KB); "
        f"o registro, com {declarado['avisos']['solicitados']} avisos, levou {gravou:.2f}s"
    )
    assert DesfechoDaConvocacao.objects.count() == quantas
    assert gravou < 60, "metade do limite de uma requisição em produção"
