"""A cancelada e o ato do cancelamento, imutáveis no banco (190, FR-9204 a FR-9206, SC-3160).

O gatilho da `0007` aceitava uma única escrita na enviada: nenhuma. A `0010` acrescenta **uma**
transição, e só ela: de `SUBMETIDA` para `CANCELADA`, com a revisão mais um, nada além disso, e só
se o ato do cancelamento já existir. Estes casos mostram as duas metades, como a role de produção:
o que o comando consegue, e o que nenhum outro caminho consegue — modelo, queryset ou SQL.
"""

import uuid

import pytest
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.utils import timezone

from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao
from processo_seletivo.inscricoes.models import (
    CancelamentoDaInscricao,
    DocumentoSubmetido,
    Inscricao,
)
from tests.fixtures.cancelamento import cancelar, enviar
from tests.fixtures.candidato import MARIA, PERFIL_DOCENTE
from tests.fixtures.papel_de_producao import como_producao  # noqa: F401

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(connection.vendor != "postgresql", reason="os gatilhos são do PostgreSQL"),
]

IMUTAVEL = "submitted enrollment"
ATO_APPEND_ONLY = "enrollment cancellations are append-only"


@pytest.fixture
def enviada(inscricao_de_maria):
    return enviar(inscricao_de_maria)


@pytest.fixture
def cancelada(enviada):
    desfecho = cancelar(enviada, motivo="PERFIL_ERRADO")
    assert desfecho.cancelada
    return desfecho.inscricao


def _ato_por_fora(inscricao):
    """O ato gravado à mão, como faria quem tentasse cancelar sem o comando."""
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    return CancelamentoDaInscricao.objects.create(
        inscricao=inscricao,
        identity_subject=inscricao.identity_subject,
        cancelada_em=timezone.now(),
        versao_vigente=VersaoConsolidada.objects.filter(edital_id=inscricao.edital_id).first(),
        motivo=CancelamentoDaInscricao.Motivo.NAO_INFORMADO,
        desafio_id=uuid.uuid4(),
    )


# ---------------------------------------------------------------------------
# O que o comando consegue
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_o_comando_cancela_como_producao(enviada, como_producao):  # noqa: F811
    """A transição cabe nos privilégios da role de produção, com o ato e a trilha."""
    with como_producao():
        desfecho = cancelar(enviada, motivo="CORRIGIR_DADOS")

    assert desfecho.cancelada
    registro = Inscricao.objects.get(pk=enviada.pk)
    assert registro.status == Inscricao.Status.CANCELADA
    assert registro.revision == enviada.revision + 1
    # O que a enviada era continua: protocolo, instante, versão aceita.
    assert registro.protocolo == enviada.protocolo
    assert registro.submitted_at == enviada.submitted_at
    assert registro.versao_aceita_id == enviada.versao_aceita_id
    ato = CancelamentoDaInscricao.objects.get(inscricao=registro)
    assert ato.motivo == "CORRIGIR_DADOS"
    assert ato.identity_subject == MARIA.subject
    assert ato.desafio_id is not None


# ---------------------------------------------------------------------------
# A transição, e só ela
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_sem_o_ato_a_transicao_e_recusada(enviada, como_producao):  # noqa: F811
    with como_producao(), pytest.raises(DatabaseError, match=IMUTAVEL), transaction.atomic():
        Inscricao.objects.filter(pk=enviada.pk).update(
            status=Inscricao.Status.CANCELADA, revision=enviada.revision + 1
        )

    assert Inscricao.objects.get(pk=enviada.pk).status == Inscricao.Status.SUBMETIDA


@pytest.mark.django_db
@pytest.mark.parametrize(
    "campos",
    [
        {"nome_civil": "Outra Pessoa"},
        {"profile_id": "00000000-0000-0000-0000-000000000999"},
        {"protocolo": "PS-OUTRO"},
    ],
    ids=["nome", "perfil", "protocolo"],
)
def test_com_o_ato_a_transicao_nao_leva_outra_mudanca_junto(enviada, como_producao, campos):  # noqa: F811
    """A comparação é da linha inteira: cancelar não pode ser a porta para reescrever a enviada."""
    _ato_por_fora(enviada)
    with como_producao(), pytest.raises(DatabaseError, match=IMUTAVEL), transaction.atomic():
        Inscricao.objects.filter(pk=enviada.pk).update(
            status=Inscricao.Status.CANCELADA, revision=enviada.revision + 1, **campos
        )


@pytest.mark.django_db
def test_com_o_ato_a_transicao_exige_a_revisao_mais_um(enviada, como_producao):  # noqa: F811
    _ato_por_fora(enviada)
    with como_producao(), pytest.raises(DatabaseError, match=IMUTAVEL), transaction.atomic():
        Inscricao.objects.filter(pk=enviada.pk).update(status=Inscricao.Status.CANCELADA)


# ---------------------------------------------------------------------------
# A cancelada
# ---------------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize(
    "comando",
    [
        "UPDATE inscricoes_inscricao SET nome_civil = 'Outra' WHERE id = %s",
        "UPDATE inscricoes_inscricao SET status = 'SUBMETIDA' WHERE id = %s",
        "UPDATE inscricoes_inscricao SET status = 'RASCUNHO' WHERE id = %s",
        "DELETE FROM inscricoes_inscricao WHERE id = %s",
    ],
    ids=["nome", "volta-a-enviada", "volta-a-rascunho", "exclusao"],
)
def test_a_cancelada_nao_muda_por_sql(cancelada, como_producao, comando):  # noqa: F811
    """Terminal (FR-9204): nem volta a valer, nem a rascunho, nem some."""
    with como_producao(), pytest.raises(DatabaseError, match=IMUTAVEL), transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(comando, [cancelada.pk])

    assert Inscricao.objects.get(pk=cancelada.pk).status == Inscricao.Status.CANCELADA


@pytest.mark.django_db
def test_a_cancelada_nao_muda_pelo_modelo(cancelada):
    cancelada.nome_civil = "Outra Pessoa"
    with pytest.raises(TypeError):
        cancelada.save()


@pytest.mark.django_db
def test_os_documentos_da_cancelada_nao_mudam(cancelada, como_producao):  # noqa: F811
    documento = DocumentoSubmetido.objects.filter(inscricao=cancelada).first()
    assert documento is not None

    with pytest.raises(TypeError):
        documento.delete()
    with como_producao(), pytest.raises(DatabaseError, match="documents"), transaction.atomic():
        DocumentoSubmetido.objects.filter(pk=documento.pk).update(nome_original="outro.pdf")


# ---------------------------------------------------------------------------
# O ato
# ---------------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize(
    "comando",
    [
        "UPDATE inscricoes_cancelamentodainscricao SET motivo = 'DESISTENCIA'"
        " WHERE inscricao_id = %s",
        "DELETE FROM inscricoes_cancelamentodainscricao WHERE inscricao_id = %s",
    ],
    ids=["motivo", "exclusao"],
)
def test_o_ato_e_append_only(cancelada, como_producao, comando):  # noqa: F811
    with como_producao(), pytest.raises(DatabaseError), transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(comando, [cancelada.pk])


@pytest.mark.django_db
def test_o_ato_e_append_only_mesmo_para_o_dono_da_tabela(cancelada):
    """O gatilho vale para quem tem o privilégio: a suíte conecta como superusuário."""
    with pytest.raises(DatabaseError, match=ATO_APPEND_ONLY), transaction.atomic():
        CancelamentoDaInscricao.objects.filter(inscricao=cancelada).update(motivo="DESISTENCIA")
    ato = CancelamentoDaInscricao.objects.get(inscricao=cancelada)
    with pytest.raises(TypeError):
        ato.save()
    with pytest.raises(TypeError):
        ato.delete()


# ---------------------------------------------------------------------------
# A unicidade entre as não canceladas (FR-9208)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_cancelada_libera_o_perfil_para_nova_inscricao(cancelada, selecao):
    nova = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)

    assert nova.pk != cancelada.pk
    assert nova.status == Inscricao.Status.RASCUNHO
    # Reabrir leva à nova, e não à cancelada (009, FR-029).
    de_novo = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    assert de_novo.pk == nova.pk


@pytest.mark.django_db
def test_duas_nao_canceladas_no_mesmo_perfil_continuam_recusadas(enviada):
    with pytest.raises(IntegrityError), transaction.atomic():
        Inscricao.objects.bulk_create(
            [
                Inscricao(
                    edital_id=enviada.edital_id,
                    identity_subject=enviada.identity_subject,
                    profile_id=enviada.profile_id,
                    created_at=timezone.now(),
                )
            ]
        )
