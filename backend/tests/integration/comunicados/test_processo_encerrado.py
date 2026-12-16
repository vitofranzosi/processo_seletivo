"""A exceção da G-1: comunicado com o Processo encerrado regularmente (192, FR-9432).

Aprovada pelo usuário em 16/12/2026, e restrita: só comunicado, só Processo **encerrado** (nunca
cancelado), sem reabrir nem mudar estado, e com o ato e a trilha dizendo que o Processo estava
encerrado. A Retificação, a prorrogação e o aviso continuam recusados com o Processo encerrado.
"""

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.comunicados.application import publicar as publicacao
from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.comunicados.models import Comunicado
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional

from .conftest import AUTORIDADE, chave, publicar_comunicado

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _encerrar(edital):
    Edital.objects.filter(pk=edital.pk).update(status=Edital.Status.ENCERRADO)
    ProcessoSeletivo.objects.filter(pk=edital.processo_id).update(
        status=ProcessoSeletivo.Status.ENCERRADO
    )


def test_publicar_e_tornar_sem_efeito_com_o_processo_encerrado(edital, ambos):
    publicar_comunicado(ambos, edital, titulo="Antes do encerramento")
    _encerrar(edital)

    publicado = publicar_comunicado(ambos, edital, titulo="Início das aulas")
    previa = publicacao.previa_do_sem_efeito(
        actor=ambos,
        edital_id=edital.id,
        numero=1,
        motivo="Substituído pelo nº 2.",
        autoridade_id=AUTORIDADE,
    )
    publicacao.publicar_sem_efeito(
        actor=ambos,
        edital_id=edital.id,
        numero=1,
        motivo="Substituído pelo nº 2.",
        assinatura_da_previa=previa.assinatura,
        declaracao_marcada=True,
        autoridade_id=AUTORIDADE,
        idempotency_key=chave(),
    )

    ato = Comunicado.objects.get(pk=publicado["id"])
    assert ato.processo_encerrado is True
    assert Comunicado.objects.get(numero=3).processo_encerrado is True
    assert Comunicado.objects.get(numero=1).processo_encerrado is False
    detalhe = RegistroAuditoria.objects.get(
        operation=nomes.PUBLICAR_OPERACAO, aggregate_id=ato.pk
    ).detalhe
    assert detalhe["processoEncerrado"] is True
    assert Edital.objects.get(pk=edital.pk).status == Edital.Status.ENCERRADO
    assert (
        ProcessoSeletivo.objects.get(pk=edital.processo_id).status
        == ProcessoSeletivo.Status.ENCERRADO
    )


def test_o_processo_cancelado_continua_recusado(edital, ambos):
    Edital.objects.filter(pk=edital.pk).update(status=Edital.Status.CANCELADO)
    ProcessoSeletivo.objects.filter(pk=edital.processo_id).update(
        status=ProcessoSeletivo.Status.CANCELADO
    )

    with pytest.raises(DomainError) as erro:
        publicar_comunicado(ambos, edital)

    assert erro.value.code == nomes.EM_EDITAL_CANCELADO


def test_a_presidencia_continua_valendo_depois_do_encerramento(edital):
    """O encerramento não inativa a comissão: o vínculo da presidência continua autorizando."""
    from django.utils import timezone

    from processo_seletivo.comissoes.models import Funcao, MembroComissao

    MembroComissao.objects.create(
        processo_id=edital.processo_id,
        identity_subject="bruno.presidente",
        funcao=Funcao.PRESIDENTE,
        criado_em=timezone.now(),
        criado_por="carlos",
    )
    _encerrar(edital)

    publicado = publicar_comunicado(ator_institucional("bruno.presidente"), edital)

    assert publicado["numero"] == 1


def test_a_excecao_nao_alcanca_nenhum_outro_ato(edital, gestor):
    """A Retificação, a prorrogação (pela comissão) e o aviso continuam recusados."""
    from processo_seletivo.avisos.application.comando import recusar_processo_em_estado_final
    from processo_seletivo.comissoes.application import comando_de_comissao
    from processo_seletivo.publicacoes.application.retificacoes import create_retification
    from processo_seletivo.publicacoes.application.selectors import effective_version

    _encerrar(edital)
    processo = ProcessoSeletivo.objects.get(pk=edital.processo_id)

    with pytest.raises(DomainError) as retificacao:
        create_retification(
            actor=ator_institucional("ana", "retificacao:elaborar"),
            edital_id=edital.id,
            data={"baseSnapshotId": str(effective_version(edital_id=edital.id).pk)},
            idempotency_key=chave(),
            correlation_id="",
        )
    with (
        pytest.raises(DomainError) as da_comissao,
        comando_de_comissao(
            actor=gestor,
            processo_id=processo.id,
            operation="validade:prorrogar",
            payload={},
            idempotency_key=chave(),
        ),
    ):
        pass
    with pytest.raises(DomainError) as aviso:
        recusar_processo_em_estado_final(processo)

    assert "estado final" in retificacao.value.detail
    assert "estado final" in da_comissao.value.detail
    assert aviso.value.status == 409
