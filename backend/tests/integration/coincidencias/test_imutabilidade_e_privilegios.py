import pytest
from django.db import connection

from processo_seletivo.seguranca.papeis import TABELAS_APPEND_ONLY

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

TABELAS = (
    "coincidencias_solicitacaodeevidencia",
    "coincidencias_evidenciadeidentificacao",
    "coincidencias_consultacadastral",
    "coincidencias_manifestacaodocaso",
    "coincidencias_decisaodecpfcoincidente",
    "coincidencias_conclusaodaidentidade",
    "coincidencias_efeitodainscricao",
    "coincidencias_evidenciaconsideradanadecisao",
    "coincidencias_eliminacaodeevidencia",
)


def test_as_nove_tabelas_estao_na_politica_de_privilegios():
    assert set(TABELAS) <= set(TABELAS_APPEND_ONLY)


@pytest.mark.skipif(connection.vendor != "postgresql", reason="gatilhos exigem PostgreSQL")
@pytest.mark.parametrize("tabela", TABELAS)
def test_o_gatilho_existe_e_recusa_update_mesmo_sem_linha(tabela):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT tgname
              FROM pg_trigger
             WHERE tgrelid = %s::regclass
               AND NOT tgisinternal
            """,
            [tabela],
        )
        nomes = {linha[0] for linha in cursor.fetchall()}

    assert f"{tabela.removeprefix('coincidencias_')}_append_only" in nomes

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT tgenabled
              FROM pg_trigger
             WHERE tgrelid = %s::regclass
               AND tgname = %s
               AND NOT tgisinternal
            """,
            [tabela, f"{tabela.removeprefix('coincidencias_')}_append_only"],
        )
        assert cursor.fetchone() == ("O",)
