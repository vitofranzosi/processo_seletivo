"""`ps-conferir-documentos` confere todo arquivo de candidato que o banco cita (240, FR-14209).

A lista de origens do script é escrita à mão, porque ele roda no servidor sem a aplicação. Uma
origem nova que ninguém ponha lá não dá erro: a restauração sem aqueles arquivos passa por boa.
"""

import pathlib
import re

import pytest
from django.apps import apps
from django.db import connection
from django.db.models import FileField

from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
from processo_seletivo.verificacao.models import EnvioDoVideo

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SCRIPT = pathlib.Path(__file__).resolve().parents[4] / "implantacao/sbin/ps-conferir-documentos"
#: O envio em curso ainda não tem resumo a conferir: o vídeo recebido, sim.
SEM_RESUMO = {EnvioDoVideo}


def _consulta():
    return re.search(r'ON_ERROR_STOP=1 -c "(.*?)"\)', SCRIPT.read_text(), re.S).group(1)


def test_o_script_le_toda_origem_de_arquivo_privado():
    partes = [" ".join(parte.split()) for parte in _consulta().split("union all")]
    origens = [
        (modelo._meta.db_table, campo.column)
        for modelo in apps.get_models()
        for campo in modelo._meta.local_fields
        if isinstance(campo, FileField)
        and isinstance(campo.storage, ArmazenamentoPrivado)
        and modelo not in SEM_RESUMO
    ]
    assert ("identidade_recuperacaodeacesso", "arquivo") in origens
    for tabela, coluna in origens:
        assert any(re.search(rf"\b{coluna}\b.* from {tabela}\b", parte) for parte in partes), (
            f"{tabela}.{coluna} não está em {SCRIPT.name}"
        )


def test_a_consulta_do_script_roda_no_banco():
    if connection.vendor != "postgresql":
        pytest.skip("a consulta é do PostgreSQL")
    with connection.cursor() as cursor:
        cursor.execute(_consulta())
        assert len(cursor.description) == 3
