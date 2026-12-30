"""O custo da página da pessoa no Apoio, com 1, 5, 12 e 30 inscrições (247, FR-14950, FR-14951)."""

import time
import uuid
from types import SimpleNamespace

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from processo_seletivo.apoio.application import pessoa
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.seguranca.domain import Actor
from tests.fixtures.divulgacao import emitir, montar_marco, pontuar, publicar_o_ato
from tests.fixtures.edital import cabe_recurso

pytestmark = [pytest.mark.django_db, pytest.mark.performance]

#: Por inscrição a mais. A medição com vinte Editais em fases diferentes está em
#: `doc/auditoria-situacao-no-apoio-2026-12-30.md`; aqui se prende o crescimento.
BASE, POR_INSCRICAO = 45, 10
#: Folgado de propósito: pega a leitura que explodiu, e não o runner lento.
SEGUNDOS_COM_TRINTA = 4


@pytest.fixture
def muitas(gestor, api_client, manager_headers, process_payload):
    """Uma pessoa classificada com recurso aberto, e as demais inscrições dela já enviadas."""
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=91,
        codigo="0791",
        janela_recursal=cabe_recurso(),
    )
    primeira, _outra = pontuar(cenario, gestor, ["90.0000", "70.0000"], primeiro=911, sufixo="91")
    cenario["ato"] = emitir(cenario, gestor, chave="emitir-247")
    publicar_o_ato(cenario, chave="publicar-247")

    def com(quantas):
        faltam = (
            quantas - Inscricao.objects.filter(identity_subject=primeira.identity_subject).count()
        )
        for _ in range(faltam):
            nova = Inscricao.objects.get(pk=primeira.pk)
            nova.pk, nova.profile_id = uuid.uuid4(), uuid.uuid4()
            nova.protocolo = f"INS-2026-{uuid.uuid4().hex[:8].upper()}"
            nova._state.adding = True
            nova.save()
        return primeira

    return com


def abrir(inscricao):
    from processo_seletivo.identidade.models import CandidateIdentity
    from tests.fixtures.candidato import registrar

    conta = CandidateIdentity.objects.filter(subject=inscricao.identity_subject).first()
    if conta is None:
        conta = registrar(
            SimpleNamespace(
                subject=inscricao.identity_subject,
                nome=inscricao.nome,
                cpf=inscricao.cpf_normalizado,
                email=inscricao.email,
                data_nascimento=None,
            )
        )
    ator = Actor("silvia.apoio", inscricao.edital.institution_scope, frozenset({"apoio:consultar"}))
    inicio = time.perf_counter()
    with CaptureQueriesContext(connection) as lidas:
        lida = pessoa.ler(ator, conta)
    return lida, len(lidas), time.perf_counter() - inicio


def test_o_custo_por_inscricao_nao_cresce(muitas):
    contas = {}
    for quantas in (1, 5, 12, 30):
        lida, consultas, segundos = abrir(muitas(quantas))
        assert len(lida.situacoes) == quantas
        contas[quantas] = consultas
        assert consultas <= BASE + POR_INSCRICAO * quantas, contas
    assert segundos < SEGUNDOS_COM_TRINTA
    # Linear, e com o custo da primeira diluído: a de trinta não paga mais por inscrição.
    assert (contas[30] - contas[12]) / 18 <= (contas[5] - contas[1]) / 4 + 1, contas
