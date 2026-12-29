"""O comunicado publicado é append-only nas três camadas, e o alvo é do mesmo Edital (192, SC-3204).

`save`/`delete` recusam no modelo; o papel de execução não tem `UPDATE` nem `DELETE`; o gatilho
recusa até o superusuário; e a FK composta recusa o alvo de outro Edital (FR-9435, FR-9445, T-002).
"""

import pytest
from django.db import IntegrityError, InternalError, ProgrammingError, connection, transaction

from processo_seletivo.comunicados.models import Comunicado
from tests.fixtures.edital import complete_draft
from tests.fixtures.publicacao import publish_original

from .conftest import publicar_comunicado

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _so_postgresql():
    if connection.vendor != "postgresql":
        pytest.skip("gatilho, privilégio e FK composta são do PostgreSQL")


def test_o_modelo_recusa_save_e_delete(edital, ambos):
    publicar_comunicado(ambos, edital)
    ato = Comunicado.objects.get()

    with pytest.raises(TypeError, match="append-only"):
        ato.save()
    with pytest.raises(TypeError, match="append-only"):
        ato.delete()


def test_o_gatilho_recusa_ate_o_superusuario(edital, ambos):
    _so_postgresql()
    publicar_comunicado(ambos, edital)

    for sql in (
        "UPDATE comunicados_comunicado SET titulo = 'outro'",
        "DELETE FROM comunicados_comunicado",
    ):
        with (
            pytest.raises((InternalError, ProgrammingError), match="append-only"),
            transaction.atomic(),
        ):
            with connection.cursor() as cursor:
                cursor.execute(sql)


def test_o_papel_de_execucao_nao_tem_update_nem_delete():
    _so_postgresql()
    from processo_seletivo.seguranca.papeis import TABELAS_APPEND_ONLY

    assert "comunicados_comunicado" in TABELAS_APPEND_ONLY
    assert "comunicados_rascunhodecomunicado" not in TABELAS_APPEND_ONLY


def test_a_fk_composta_recusa_alvo_de_outro_edital(
    edital, ambos, api_client, manager_headers, process_payload
):
    _so_postgresql()
    publicar_comunicado(ambos, edital)
    outro = publish_original(
        api_client,
        {**manager_headers, "HTTP_IDEMPOTENCY_KEY": "outro-edital-192"},
        {
            **process_payload,
            "institutionalCode": "PS-192-OUTRO",
            "firstEdital": {
                "number": "02",
                "year": 2026,
                "contactEmail": "selecao@exemplo.test",
                "title": "Outro Edital",
            },
        },
        draft=complete_draft(seed=2),
    )
    publicar_comunicado(ambos, outro)
    alvo_de_outro_edital = Comunicado.objects.get(edital=edital)
    modelo = Comunicado.objects.get(edital=outro)

    with pytest.raises(IntegrityError, match="fk_comunicado_alvo_do_mesmo_edital"):
        with transaction.atomic():
            Comunicado.objects.create(
                edital=outro,
                numero=2,
                titulo="Sem efeito de outro Edital",
                conteudo_publico=b"{}",
                conteudo_publico_hash="0" * 64,
                documento=b"%PDF",
                documento_hash="0" * 64,
                publicado_por="x",
                publicado_em=modelo.publicado_em,
                signatario_id=modelo.signatario_id,
                signatario_nome="x",
                signatario_cargo="x",
                declaracao="x",
                torna_sem_efeito=alvo_de_outro_edital,
                motivo_do_sem_efeito="motivo qualquer",
            )


def test_o_numero_e_unico_por_edital(edital, ambos):
    publicar_comunicado(ambos, edital)
    modelo = Comunicado.objects.get()

    with pytest.raises((IntegrityError, ProgrammingError)), transaction.atomic():
        Comunicado.objects.create(
            edital=edital,
            numero=1,
            titulo="Repetido",
            conteudo_publico=b"{}",
            conteudo_publico_hash="0" * 64,
            documento=b"%PDF",
            documento_hash="0" * 64,
            publicado_por="x",
            publicado_em=modelo.publicado_em,
            signatario_id=modelo.signatario_id,
            signatario_nome="x",
            signatario_cargo="x",
            declaracao="x",
        )
