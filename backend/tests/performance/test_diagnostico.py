"""O diagnóstico cabe no tempo que promete, com dez mil documentos registrados (222, SC-6005).

A verificação contínua roda de cinco em cinco minutos, em produção, para sempre: o custo dela não
pode crescer com o uso do sistema. A única verificação que lê arquivo de candidato é a amostra de
integridade, e ela tem teto — duzentos documentos, e não dez mil.
"""

import time
import uuid

import pytest
from django.utils import timezone

from processo_seletivo.diagnostico.application import executar
from processo_seletivo.diagnostico.domain import nomes

pytestmark = [pytest.mark.django_db, pytest.mark.performance]

DOCUMENTOS = 10_000


@pytest.fixture
def dez_mil_documentos(inscricao_de_maria):
    from processo_seletivo.inscricoes.models import DocumentoSubmetido
    from tests.fixtures.comissao import anexar

    modelo = anexar(inscricao_de_maria, uuid.uuid4())
    agora = timezone.now()
    DocumentoSubmetido.objects.bulk_create(
        DocumentoSubmetido(
            inscricao=inscricao_de_maria,
            requirement_id=uuid.uuid4(),
            arquivo=modelo.arquivo.name,
            nome_original=modelo.nome_original,
            tamanho=modelo.tamanho,
            content_hash=modelo.content_hash,
            uploaded_at=agora,
        )
        for _ in range(DOCUMENTOS - 1)
    )
    return DOCUMENTOS


def test_a_continua_termina_em_ate_cinco_segundos(dez_mil_documentos):
    inicio = time.monotonic()
    dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA).dados
    assert time.monotonic() - inicio < 5
    assert len(dados["verificacoes"]) == 23


def test_a_completa_termina_em_ate_trinta_segundos_e_le_so_a_amostra(dez_mil_documentos):
    inicio = time.monotonic()
    dados = executar.executar(conjunto=nomes.COMPLETA, origem=nomes.DO_COMANDO).dados
    assert time.monotonic() - inicio < 30
    amostra = next(v for v in dados["verificacoes"] if v["codigo"] == "documentos-integridade")
    assert amostra["situacao"] == nomes.OPERACIONAL
    assert amostra["evidencia"].startswith("200 conferidos")
