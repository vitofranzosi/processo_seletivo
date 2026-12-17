"""A suspensão e a retomada são append-only nas três camadas, e as duas invariantes moram no banco.

`save`/`delete` recusam no modelo; o papel de execução não tem `UPDATE` nem `DELETE`; o gatilho
recusa até o superusuário; a segunda suspensão aberta é recusada pelo gatilho `BEFORE INSERT`, e a
segunda retomada pela unicidade (194, FR-9602, FR-9610, FR-9683).
"""

import pytest
from django.db import IntegrityError, InternalError, ProgrammingError, connection, transaction

from processo_seletivo.inscricoes.models import RetomadaDasInscricoes, SuspensaoDasInscricoes
from processo_seletivo.seguranca.papeis import TABELAS_APPEND_ONLY
from tests.fixtures.suspensao import retomar, suspender

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _so_postgresql():
    if connection.vendor != "postgresql":
        pytest.skip("gatilho e privilégio são do PostgreSQL")


def _copia(ato, **diferente):
    """Os campos de um ato gravado, para tentar gravar outro igual contornando a aplicação."""
    campos = {
        campo.attname: getattr(ato, campo.attname)
        for campo in ato._meta.concrete_fields
        if campo.attname != "id"
    }
    campos.update(diferente)
    return campos


def test_o_modelo_recusa_save_e_delete(selecao):
    suspender(selecao)
    ato = SuspensaoDasInscricoes.objects.get()

    with pytest.raises(TypeError, match="append-only"):
        ato.save()
    with pytest.raises(TypeError, match="append-only"):
        ato.delete()


def test_o_gatilho_recusa_ate_o_superusuario(selecao):
    _so_postgresql()
    suspender(selecao)
    retomar(selecao)

    for sql in (
        "UPDATE inscricoes_suspensaodasinscricoes SET motivo = 'outro motivo qualquer'",
        "DELETE FROM inscricoes_suspensaodasinscricoes",
        "UPDATE inscricoes_retomadadasinscricoes SET motivo = 'outro motivo qualquer'",
        "DELETE FROM inscricoes_retomadadasinscricoes",
    ):
        with (
            pytest.raises((InternalError, ProgrammingError), match="append-only"),
            transaction.atomic(),
        ):
            with connection.cursor() as cursor:
                cursor.execute(sql)


def test_as_duas_tabelas_estao_entre_as_append_only():
    assert "inscricoes_suspensaodasinscricoes" in TABELAS_APPEND_ONLY
    assert "inscricoes_retomadadasinscricoes" in TABELAS_APPEND_ONLY


def test_o_banco_recusa_a_segunda_suspensao_aberta(selecao):
    """FR-9602: com a aplicação contornada, o gatilho é quem recusa."""
    _so_postgresql()
    suspender(selecao)
    primeira = SuspensaoDasInscricoes.objects.get()

    with pytest.raises(IntegrityError, match="sem retomada"), transaction.atomic():
        SuspensaoDasInscricoes.objects.create(**_copia(primeira, numero=2))


def test_depois_da_retomada_o_banco_aceita_nova_suspensao(selecao):
    _so_postgresql()
    suspender(selecao)
    retomar(selecao)
    primeira = SuspensaoDasInscricoes.objects.get()

    SuspensaoDasInscricoes.objects.create(**_copia(primeira, numero=2))

    assert SuspensaoDasInscricoes.objects.count() == 2


def test_o_banco_recusa_a_segunda_retomada_da_mesma_suspensao(selecao):
    """FR-9610: o `OneToOne` é a recusa."""
    suspender(selecao)
    retomar(selecao)
    primeira = RetomadaDasInscricoes.objects.get()

    with pytest.raises(IntegrityError), transaction.atomic():
        RetomadaDasInscricoes.objects.create(**_copia(primeira))


def test_o_motivo_curto_e_recusado_pelo_banco(selecao):
    _so_postgresql()
    suspender(selecao)
    retomar(selecao)
    primeira = SuspensaoDasInscricoes.objects.get()

    with pytest.raises(IntegrityError, match="ck_suspensao_motivo"), transaction.atomic():
        SuspensaoDasInscricoes.objects.create(**_copia(primeira, numero=2, motivo="  curto  "))
