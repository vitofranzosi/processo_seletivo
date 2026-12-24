"""Banco, estrutura e a proteção dos registros imutáveis (222, FR-12418, FR-12419)."""

from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.sondas.base import Leitura


def banco(contexto) -> Leitura:
    """Lê e grava sem deixar dado: uma tabela temporária, numa transação desfeita (FR-12401)."""
    if connection.vendor != "postgresql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return Leitura(
            nomes.NAO_VERIFICADO,
            "O banco respondeu, mas este ambiente não usa PostgreSQL: a gravação não foi testada.",
        )
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_setting('server_version')")
            versao = cursor.fetchone()[0].split(" ")[0]
            cursor.execute("CREATE TEMP TABLE diagnostico_gravacao (n int) ON COMMIT DROP")
            cursor.execute("INSERT INTO diagnostico_gravacao VALUES (1) RETURNING n")
            gravou = cursor.fetchone() == (1,)
        transaction.set_rollback(True)
    if not gravou:
        return Leitura(nomes.FALHA, f"PostgreSQL {versao}: a gravação de teste não se confirmou.")
    return Leitura(
        nomes.OPERACIONAL,
        f"PostgreSQL {versao}. A aplicação leu e gravou numa área temporária, desfeita em seguida.",
    )


def estrutura(contexto) -> Leitura:
    executor = MigrationExecutor(connection)
    pendentes = executor.migration_plan(executor.loader.graph.leaf_nodes())
    if pendentes:
        return Leitura(
            nomes.FALHA,
            f"{len(pendentes)} migrações pendentes: a versão implantada espera uma estrutura que "
            "o banco ainda não tem.",
        )
    aplicadas = len(executor.loader.applied_migrations)
    return Leitura(nomes.OPERACIONAL, f"{aplicadas} migrações aplicadas, nenhuma pendente.")


def registros_imutaveis(contexto) -> Leitura:
    """As duas camadas de cada tabela protegida, lidas pelo próprio papel da aplicação.

    O provisionamento conta a primeira — o privilégio ausente —, e só na implantação. Aqui se conta
    também a segunda, o gatilho, e a qualquer hora: uma tabela nova que a segunda passada não
    trancou aceita alteração em silêncio até alguém olhar.
    """
    if connection.vendor != "postgresql":
        return Leitura(nomes.NAO_VERIFICADO, "A proteção das tabelas só existe no PostgreSQL.")
    from processo_seletivo.seguranca.papeis import TABELAS_APPEND_ONLY

    tabelas = list(TABELAS_APPEND_ONLY)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT count(*) FILTER (WHERE to_regclass('public.' || nome) IS NULL),
                   count(*) FILTER (
                       WHERE to_regclass('public.' || nome) IS NOT NULL
                         AND (has_table_privilege(current_user, 'public.' || nome, 'UPDATE')
                              OR has_table_privilege(current_user, 'public.' || nome, 'DELETE')))
              FROM unnest(%s::text[]) AS nome
            """,
            [tabelas],
        )
        ausentes, abertas = cursor.fetchone()
        cursor.execute(
            """
            SELECT count(DISTINCT c.relname)
              FROM pg_trigger t
              JOIN pg_class c ON c.oid = t.tgrelid
              JOIN pg_namespace n ON n.oid = c.relnamespace
             WHERE NOT t.tgisinternal AND t.tgenabled <> 'D'
               AND n.nspname = 'public' AND c.relname = ANY(%s)
            """,
            [tabelas],
        )
        com_gatilho = cursor.fetchone()[0]
    total = len(tabelas)
    sem_privilegio = total - ausentes - abertas
    frase = (
        f"{sem_privilegio} de {total} tabelas sem alteração nem exclusão para a aplicação; "
        f"{com_gatilho} de {total} com gatilho ativo."
    )
    if ausentes:
        frase += f" {ausentes} ainda não existem neste banco."
    integra = sem_privilegio == total and com_gatilho == total
    return Leitura(nomes.OPERACIONAL if integra else nomes.FALHA, frase)
