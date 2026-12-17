"""Os avisos da suspensão e da retomada (194, FR-9646 a FR-9648, FR-9677, FR-9678, SC-3409)."""

import pytest

from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso
from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao
from processo_seletivo.inscricoes.domain.periodo import SUSPENSO
from processo_seletivo.inscricoes.models import SuspensaoDasInscricoes
from tests.fixtures.cancelamento import enviar
from tests.fixtures.candidato import JOAO, MARIA, PERFIL_DOCENTE, PERFIL_TECNICO
from tests.fixtures.suspensao import MOTIVO, retomar, suspender

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _destinatarios(origem):
    return list(
        DestinatarioDoAviso.objects.filter(aviso__origem=origem).values_list(
            "inscricao__identity_subject", "aviso__assunto"
        )
    )


def test_a_suspensao_avisa_quem_tem_rascunho_e_quem_enviou(selecao, candidatos_registrados):
    abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    enviar(abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE))

    declarado = suspender(selecao)

    assert declarado["avisos"] == 2
    assert Aviso.objects.filter(origem=nomes.SUSPENSAO).count() == 2
    sujeitos = {sujeito for sujeito, _ in _destinatarios(nomes.SUSPENSAO)}
    assert sujeitos == {JOAO.subject, MARIA.subject}
    ato = SuspensaoDasInscricoes.objects.get()
    assert set(Aviso.objects.values_list("ato_da_suspensao", flat=True)) == {ato.id}


def test_quem_tem_rascunho_e_inscricao_enviada_recebe_um_aviso_so(selecao, candidatos_registrados):
    enviar(abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE))
    abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO)

    suspender(selecao)

    destinatarios = _destinatarios(nomes.SUSPENSAO)
    assert len(destinatarios) == 1
    assert "continua enviada" in Aviso.objects.get(origem=nomes.SUSPENSAO).corpo


def test_o_aviso_nao_leva_o_motivo(selecao, candidatos_registrados):
    """FR-9648: o motivo está no documento; o e-mail cita o documento e a página."""
    abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)

    suspender(selecao)

    aviso = Aviso.objects.get(origem=nomes.SUSPENSAO)
    assert MOTIVO not in aviso.corpo
    assert "Edital e documentos" in aviso.corpo


def test_a_retomada_avisa_so_quem_tem_rascunho(selecao, candidatos_registrados):
    abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    enviar(abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE))
    suspender(selecao)

    declarado = retomar(selecao)

    assert declarado["avisos"] == 1
    assert {s for s, _ in _destinatarios(nomes.RETOMADA)} == {JOAO.subject}


def test_sem_ninguem_o_ato_sai_sem_aviso(selecao):
    """FR-9677."""
    declarado = suspender(selecao)

    assert declarado["avisos"] == 0
    assert not Aviso.objects.exists()


def test_com_os_avisos_desligados_o_ato_vale_e_nada_sai(selecao, candidatos_registrados, settings):
    """FR-9678: a chave dos avisos não impede o ato."""
    settings.AVISOS_AOS_CANDIDATOS = False
    abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)

    suspender(selecao)

    assert not Aviso.objects.exists()
    from django.utils import timezone

    from processo_seletivo.inscricoes.application.suspensao import suspensao_aberta
    from processo_seletivo.inscricoes.domain.periodo import periodo_de_inscricoes
    from processo_seletivo.publicacoes.application.selectors import effective_version

    periodo = periodo_de_inscricoes(
        effective_version(edital_id=selecao.id).content,
        timezone.now(),
        suspensao=suspensao_aberta(selecao.id),
    )
    assert periodo.estado == SUSPENSO


def test_a_linha_do_ato_grava_os_avisos_que_sairam(selecao, candidatos_registrados):
    """FR-9682: a linha append-only diz o mesmo número que a trilha e os avisos criados."""
    from processo_seletivo.inscricoes.models import RetomadaDasInscricoes

    abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    enviar(abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE))

    suspensa = suspender(selecao)
    retomada = retomar(selecao)

    assert suspensa["avisos"] == SuspensaoDasInscricoes.objects.get().avisos_criados == 2
    assert retomada["avisos"] == RetomadaDasInscricoes.objects.get().avisos_criados == 1


def test_a_retomada_avisa_quem_tem_rascunho_mesmo_com_outra_inscricao_enviada(
    selecao, candidatos_registrados
):
    """FR-9646: na retomada não há aviso de enviada, e o rascunho de outro Perfil precisa saber."""
    enviar(abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE))
    abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO)
    suspender(selecao)

    declarado = retomar(selecao)

    assert declarado["avisos"] == 1
    assert {s for s, _ in _destinatarios(nomes.RETOMADA)} == {MARIA.subject}
