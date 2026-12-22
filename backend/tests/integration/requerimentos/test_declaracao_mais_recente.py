"""Vence a última declaração da pessoa, na inscrição ou no requerimento (205, D-003, R-007)."""

import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.requerimentos.application.residencia import declaracao_mais_recente
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

AGORA = timezone.now()
SERRA = residencia.ler("ES", "Serra")
VITORIA = residencia.ler("ES", "Vitória")
FORA = residencia.Resposta(residencia.EXTERIOR)


@pytest.fixture
def pessoa(inscricao):
    """A inscrição da pasta é a do requerimento; as de cada caso nascem ao lado dela."""
    return inscricao


def _inscrita(pessoa, resposta, *, dias, subject=None):
    return Inscricao.objects.create(
        identity_subject=subject or pessoa.identity_subject,
        edital=pessoa.edital,
        profile_id=uuid.uuid4(),
        created_at=AGORA - timedelta(days=dias),
        **resposta.colunas(),
    )


def _enviado(pessoa, versao, campos, *, dias, **lugar):
    momento = AGORA - timedelta(days=dias)
    return RequerimentoDeMatricula.objects.create(
        inscricao=pessoa,
        status=nomes.ENVIADO,
        disponibilizado_em=momento,
        created_at=momento,
        enviado_em=momento,
        versao_aceita=versao,
        declaracao_hash="0" * 64,
        declaracao_aceita_em=momento,
        **{**campos, **lugar},
    )


def _dita(pessoa):
    return declaracao_mais_recente(pessoa.identity_subject)


def test_quem_nunca_disse_comeca_em_branco(pessoa):
    assert _dita(pessoa) == residencia.Resposta()


def test_entre_inscricoes_vence_a_mais_nova(pessoa):
    _inscrita(pessoa, SERRA, dias=9)
    _inscrita(pessoa, FORA, dias=3)
    _inscrita(pessoa, residencia.Resposta(), dias=1)

    assert _dita(pessoa) == FORA, "a que não respondeu não conta como declaração"


def test_a_de_outra_pessoa_nao_entra(pessoa):
    _inscrita(pessoa, SERRA, dias=1, subject="cand:outra")

    assert _dita(pessoa) == residencia.Resposta()


@pytest.mark.parametrize(
    ("dias_da_inscricao", "esperada"), [(9, VITORIA), (1, SERRA)], ids=["mais velha", "mais nova"]
)
def test_o_requerimento_disputa_pela_data_do_envio(
    pessoa, versao_consolidada, campos_declarados, dias_da_inscricao, esperada
):
    _inscrita(pessoa, SERRA, dias=dias_da_inscricao)
    _enviado(pessoa, versao_consolidada, campos_declarados, dias=5)

    assert _dita(pessoa) == esperada


def test_municipio_fora_da_lista_conta_como_nao_dito(pessoa, versao_consolidada, campos_declarados):
    _inscrita(pessoa, SERRA, dias=9)
    _enviado(pessoa, versao_consolidada, campos_declarados, dias=1, municipio="Vitoriosa")

    assert _dita(pessoa) == SERRA


def test_o_rascunho_do_requerimento_nao_e_declaracao(rascunho):
    assert _dita(rascunho.inscricao) == residencia.Resposta()
