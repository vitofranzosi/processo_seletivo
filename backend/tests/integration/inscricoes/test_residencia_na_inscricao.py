"""A resposta sobre onde a pessoa mora, do rascunho ao congelamento (205, FR-10916 a FR-10918)."""

import pytest
from django.db import DatabaseError, IntegrityError, connection, transaction

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.requerimento import submeter
from tests.fixtures.residencia import (
    SERRA,
    abrir,
    com_documentos,
    lugar,
    publicar_perguntando,
    responder,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

SEM_NADA = ("", "", "", "")
EM_SERRA = ("MUNICIPIO", "Serra", "ES", "3205002")


@pytest.fixture
def selecao_que_pergunta(raiz_de_arquivos, api_client, manager_headers, process_payload):
    return publicar_perguntando(api_client, manager_headers, process_payload)


def test_o_rascunho_convive_com_a_pergunta_sem_resposta(selecao_que_pergunta):
    pronta = com_documentos(abrir(selecao_que_pergunta))

    assert lugar(pronta) == SEM_NADA


def test_o_envio_sem_resposta_e_recusado_e_nada_muda(selecao_que_pergunta):
    pronta = com_documentos(abrir(selecao_que_pergunta))

    with pytest.raises(DomainError) as recusa:
        submeter(pronta)

    assert (recusa.value.code, recusa.value.status) == ("residence_required", 422)
    assert "Prefiro não informar" in recusa.value.detail
    pronta.refresh_from_db()
    assert pronta.status == Inscricao.Status.RASCUNHO


@pytest.mark.parametrize(
    ("resposta", "gravado"),
    [
        (SERRA, EM_SERRA),
        ({"estado": "EXTERIOR", "municipio": ""}, ("EXTERIOR", "", "", "")),
        ({"estado": "NAO_INFORMADA", "municipio": ""}, ("NAO_INFORMADA", "", "", "")),
    ],
)
def test_cada_resposta_permite_enviar_e_congela(selecao_que_pergunta, resposta, gravado):
    pronta = responder(com_documentos(abrir(selecao_que_pergunta)), resposta)

    enviada = submeter(pronta)

    assert enviada.status == Inscricao.Status.SUBMETIDA
    assert lugar(enviada) == gravado


def test_trocar_a_resposta_nao_deixa_resto(selecao_que_pergunta):
    inscricao = responder(abrir(selecao_que_pergunta), SERRA)
    assert lugar(inscricao) == EM_SERRA

    trocada = responder(inscricao, {"estado": "NAO_INFORMADA", "municipio": "Serra"})

    assert lugar(trocada) == ("NAO_INFORMADA", "", "", "")


def test_gravar_outro_campo_nao_apaga_a_resposta(selecao_que_pergunta):
    inscricao = responder(abrir(selecao_que_pergunta), SERRA)

    assert lugar(com_documentos(inscricao)) == EM_SERRA


def test_sem_a_pergunta_o_valor_recebido_e_ignorado(inscricao_de_maria):
    """FR-10918: nem grava, nem recusa — inclusive um valor que não passaria na lista."""
    gravada = responder(inscricao_de_maria, {"estado": "ES", "municipio": "Lugar Nenhum"})

    assert lugar(gravada) == SEM_NADA
    assert submeter(com_documentos(gravada)).status == Inscricao.Status.SUBMETIDA


@pytest.mark.parametrize(
    "contradicao",
    [
        {"residencia_especie": "MUNICIPIO"},
        {"residencia_especie": "EXTERIOR", "residencia_municipio": "Serra"},
        {"residencia_municipio": "Serra", "residencia_uf": "ES"},
        {"residencia_especie": "OUTRA"},
    ],
)
def test_o_banco_recusa_meia_resposta(selecao_que_pergunta, contradicao):
    inscricao = abrir(selecao_que_pergunta)

    with pytest.raises(IntegrityError), transaction.atomic():
        Inscricao.objects.filter(pk=inscricao.pk).update(**contradicao)


@pytest.mark.skipif(connection.vendor != "postgresql", reason="o gatilho é do PostgreSQL")
def test_a_enviada_nao_muda_nem_por_escrita_direta(selecao_que_pergunta):
    enviada = submeter(responder(com_documentos(abrir(selecao_que_pergunta)), SERRA))

    with pytest.raises(DatabaseError, match="immutable"), transaction.atomic():
        Inscricao.objects.filter(pk=enviada.pk).update(residencia_municipio="Vitória")

    enviada.refresh_from_db()
    assert lugar(enviada) == EM_SERRA
