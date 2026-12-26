"""Indeferir quem ainda está no prazo pede ciência, conferida pelo comando (152, história 2).

**A mesma leitura libera o não atendimento**: onde ele ainda é recusado pelo prazo, o indeferimento
de quem deve algum documento pede a marca. A tela tem o teste dela em
`tests/interface/test_indeferimento_no_prazo.py`.
"""

from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from processo_seletivo.ocupacao.models import EfeitoDeOcupacao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as j

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def indeferir(cenario, gestor, convocacao, *, especie=nomes.INDEFERIMENTO, chave="152", **extra):
    return desfechar(
        actor=gestor,
        processo_id=cenario[0].processo_id,
        convocacao_id=convocacao.id,
        especie=especie,
        fundamento="Documentação não atendida.",
        idempotency_key=chave,
        correlation_id="teste-152",
        **extra,
    )


def recusado(cenario, gestor, convocacao, **extra):
    with pytest.raises(DomainError) as recusa:
        indeferir(cenario, gestor, convocacao, **extra)
    assert recusa.value.code == nomes.CIENCIA_DO_PRAZO_EM_CURSO
    assert (recusa.value.status, recusa.value.campo) == (422, "ciencia_do_prazo")
    assert not DesfechoDaConvocacao.objects.exists()
    assert not EfeitoDeOcupacao.objects.exists()
    return recusa.value.detail


def trilha():
    return RegistroAuditoria.objects.filter(operation="CONVOCACAO_DESFECHAR").latest("occurred_at")


def test_no_prazo_so_com_a_ciencia_e_a_trilha_guarda_o_vencimento(fx):
    """Cenários 2 e 3, FR-5805, FR-5806, SC-1901."""
    cenario = j.certame(fx, prefixo="152-prazo", documentos=d.documentos_do_bolsista())
    _, convocacao = j.convocar(cenario, fx.gestor, letra="152prazo")

    assert "Ficha de Cadastramento" in recusado(cenario, fx.gestor, convocacao)
    indeferir(cenario, fx.gestor, convocacao, ciencia_do_prazo=True)

    registro = trilha()
    vencimento = timezone.localtime(convocacao.vencimento)
    assert f"prazo em curso, vencendo em {vencimento:%d/%m/%Y %H:%M}." in registro.reason
    ciencia = registro.detalhe["cienciaDoPrazo"]
    assert ciencia["vencimento"] == convocacao.vencimento.isoformat()
    assert ciencia["enviadoEm"]
    assert "Ficha de Cadastramento" in ", ".join(ciencia["pendentes"])


@pytest.mark.parametrize("especie", [nomes.DESISTENCIA_EXPRESSA, nomes.RECLASSIFICACAO])
def test_nenhum_outro_desfecho_passa_a_depender_do_prazo(fx, especie):
    """FR-5808."""
    cenario = j.certame(fx, prefixo="152-outros", documentos=d.documentos_do_bolsista())
    _, convocacao = j.convocar(cenario, fx.gestor, letra="152outros")

    indeferir(cenario, fx.gestor, convocacao, especie=especie)

    assert "prazo em curso" not in trilha().reason


def test_vencido_ou_com_tudo_conforme_nada_se_pede(fx):
    """Cenário 5, os dois lados."""
    cenario = j.certame(fx, prefixo="152-livre", documentos=d.documentos_do_bolsista())
    _, convocacao = j.convocar(cenario, fx.gestor, letra="152livre")

    depois = timezone.now() + timedelta(days=9)
    with mock.patch("django.utils.timezone.now", return_value=depois):
        indeferir(cenario, fx.gestor, convocacao)

    assert DesfechoDaConvocacao.objects.get().especie == nomes.INDEFERIMENTO
    assert "prazo em curso" not in trilha().reason


def test_com_os_documentos_conformes_nada_se_pede(fx):
    cenario = j.certame(fx, prefixo="152-conf", documentos=d.documentos_do_bolsista())
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="152conf")
    d.apresentar(pessoa, convocacao, d.FICHA)
    d.conferir(fx.gestor, convocacao, d.FICHA, "CONFORME", chave="152-c")

    indeferir(cenario, fx.gestor, convocacao)

    assert DesfechoDaConvocacao.objects.get().especie == nomes.INDEFERIMENTO


def test_o_requerimento_por_enviar_conta_como_documento(fx):
    """A leitura da 211 (FR-11524): com o prazo aberto, a pessoa ainda pode enviá-lo."""
    cenario = j.certame(
        fx, prefixo="152-req", documentos=d.documentos_do_bolsista(), requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="152req")
    d.apresentar(pessoa, convocacao, d.FICHA)
    d.conferir(fx.gestor, convocacao, d.FICHA, "CONFORME", chave="152-c")

    assert "Requerimento de Matrícula" in recusado(cenario, fx.gestor, convocacao)


def test_sem_vencimento_ou_sem_comunicacao_a_ciencia_e_a_mesma(fx):
    """FR-5804: o relógio que nem começou não venceu."""
    cenario = d.montar(
        fx.gestor,
        fx.api_client,
        fx.manager_headers,
        fx.process_payload,
        documentos=d.documentos_do_bolsista(),
        prefixo="152-sem",
    )
    _, convocacao = d.convocar_primeira(cenario, fx.gestor, vencimento=None)

    recusado(cenario, fx.gestor, convocacao)
    d.comunicar(cenario[0], fx.gestor, convocacao)
    recusado(cenario, fx.gestor, convocacao)
    indeferir(cenario, fx.gestor, convocacao, ciencia_do_prazo=True)

    registro = trilha()
    assert "sem vencimento informado" in registro.reason
    assert registro.detalhe["cienciaDoPrazo"]["vencimento"] is None
