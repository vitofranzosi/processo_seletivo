"""SC-3105: em pares de prorrogações concorrentes, exatamente uma grava por par (187, T059).

A serialização é estrutural — a trava do Processo, que todo ato da comissão toma, e a constraint do
número —, e este teste a exerce de verdade: dois fios, cada um com a sua conexão e a sua chave,
soltos juntos por uma barreira, sobre Editais distintos. Cada par é um Edital: a regra dá uma única
prorrogação, e depois dela o par seguinte só confirmaria a recusa pela regra, e não pela trava.

O Edital é o leve de `publish_original`, com o início gravado direto (inserir é o que a tabela
append-only aceita), por fundamento externo: o cenário da convocação, por par, não caberia na suíte.
São os cem pares da SC, e cabem: o Edital leve custa pouco, e os cem rodam em ~11 s.
`VALIDADE_PARES_CONCORRENTES` muda o número, para medir sem esperar.
"""

import os
import threading
from datetime import date

import pytest
from django.db import connection, connections
from django.utils import timezone

from processo_seletivo.divulgacao.application import validade
from processo_seletivo.divulgacao.models import InicioDaValidade, ProrrogacaoDaValidade
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.edital import complete_draft
from tests.fixtures.publicacao import publish_original
from tests.integration.divulgacao.test_validade_em_execucao import DOIS_ANOS_UMA_VEZ

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PARES = int(os.environ.get("VALIDADE_PARES_CONCORRENTES", "100"))


def _edital_com_inicio(api_client, manager_headers, process_payload, n):
    edital = publish_original(
        api_client,
        {**manager_headers, "HTTP_IDEMPOTENCY_KEY": f"concorrentes-187-{n:010d}"},
        {
            **process_payload,
            "institutionalCode": f"PS-187-{n:04d}",
            "firstEdital": {
                "number": f"{n + 100}",
                "year": 2026,
                "contactEmail": "selecao@exemplo.test",
                "title": f"Edital {n}",
            },
        },
        # Identificadores próprios por Edital: os do rascunho padrão são fixos, e o segundo Edital
        # colidiria com o primeiro.
        draft=complete_draft(seed=n + 1),
        antes_de_submeter=lambda e: Edital.objects.filter(pk=e.pk).update(
            validade=DOIS_ANOS_UMA_VEZ
        ),
    )
    InicioDaValidade.objects.create(
        edital=edital,
        versao=effective_version(edital_id=edital.id),
        fundamento=validade.ATO_EXTERNO,
        ato_externo_identificacao=f"Portaria {n}/2026",
        ato_externo_referencia="https://exemplo.test/portaria",
        data_do_inicio=date.today(),
        registrado_por="carlos",
        registrado_em=timezone.now(),
    )
    return edital


def test_cada_par_concorrente_grava_exatamente_uma(
    gestor, api_client, manager_headers, process_payload
):
    if connection.vendor != "postgresql":
        pytest.skip("concorrência validada somente no PostgreSQL")
    editais = [
        _edital_com_inicio(api_client, manager_headers, process_payload, n) for n in range(PARES)
    ]

    for edital in editais:
        partida = threading.Barrier(2, timeout=20)
        desfechos = {}

        def prorrogar(nome, edital=edital, partida=partida, desfechos=desfechos):
            try:
                partida.wait()
                validade.prorrogar(
                    actor=gestor,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    autoridade_id=str(AUTORIDADE_DA_SUITE),
                    motivo="Demanda do semestre.",
                    idempotency_key=f"par-{edital.id}-{nome}",
                )
                desfechos[nome] = "gravou"
            except DomainError as recusa:
                desfechos[nome] = recusa.code
            finally:
                connections.close_all()

        fios = [threading.Thread(target=prorrogar, args=(nome,)) for nome in ("a", "b")]
        for fio in fios:
            fio.start()
        for fio in fios:
            fio.join(timeout=40)

        assert not any(fio.is_alive() for fio in fios), desfechos
        assert list(desfechos.values()).count("gravou") == 1, desfechos
        assert ProrrogacaoDaValidade.objects.filter(edital=edital).count() == 1
