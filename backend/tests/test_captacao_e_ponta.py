"""A central de captação é **ponta**, e isto é prova de import (232, D-001).

Nenhum ato do certame pode passar a depender de uma tela de televisão. A direção contrária, a
central ler as outras apps, é a natureza dela.
"""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"
APP = "processo_seletivo.captacao"


def _importa_a_central(caminho):
    for no in ast.walk(ast.parse(caminho.read_text(encoding="utf-8"))):
        nomes = (
            [alias.name for alias in no.names]
            if isinstance(no, ast.Import)
            else [no.module or "", *(f"{no.module}.{alias.name}" for alias in no.names)]
            if isinstance(no, ast.ImportFrom)
            else []
        )
        if any(nome == APP or nome.startswith(f"{APP}.") for nome in nomes):
            return True
    return False


def test_nenhum_app_importa_a_central():
    culpados = [
        str(caminho.relative_to(RAIZ))
        for caminho in RAIZ.rglob("*.py")
        if caminho.relative_to(RAIZ).parts[0] != "captacao" and _importa_a_central(caminho)
    ]
    assert culpados == []


def test_o_painel_nao_grava_nada():
    """FR-13414: consultar não escreve. O convite (233) e o link da TV (234) gravam, e moram nos
    módulos deles; a última consulta da TV é a exceção escrita da FR-13610, em `televisoes.py`."""
    escritas = {
        "save",
        "create",
        "bulk_create",
        "update_or_create",
        "get_or_create",
        "delete",
    }
    achadas = {
        no.func.attr
        for caminho in (
            RAIZ / "captacao" / nome for nome in ("views.py", "leitura.py", "acesso.py")
        )
        for no in ast.walk(ast.parse(caminho.read_text(encoding="utf-8")))
        if isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute)
    }
    assert achadas & escritas == set()
