"""A medição da jornada é **ponta**: nada do certame decide por ela (266, FR-17019).

Uma regra que lesse a jornada mudaria quando a linha se fechasse, ou quando a gravação falhasse — e
ela pode falhar, por construção. O portal só escreve, a limpeza fecha, e o relatório lê.
"""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"
APP = "processo_seletivo.jornada_de_inscricao"
PERMITIDO = {
    "portal/views.py": {"coleta"},
    "seguranca/management/commands/limpar_registros_expirados.py": {"fechamento.fechar_as_paradas"},
    "interface/jornada_de_inscricao.py": {
        "leitura",
        "coleta.ligada",
        "models.Comeco",
        "models.Etapa",
    },
}


def _importados(caminho):
    for no in ast.walk(ast.parse(caminho.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            yield from (alias.name for alias in no.names if alias.name.startswith(APP))
        elif isinstance(no, ast.ImportFrom) and (no.module or "").startswith(APP):
            yield from (f"{no.module}.{alias.name}" for alias in no.names)


def test_so_o_portal_escreve_e_so_o_relatorio_le():
    achados = {}
    for caminho in RAIZ.rglob("*.py"):
        relativo = str(caminho.relative_to(RAIZ))
        if relativo.startswith("jornada_de_inscricao/"):
            continue
        nomes = {nome.removeprefix(f"{APP}.") for nome in _importados(caminho)}
        if nomes:
            achados[relativo] = nomes
    assert achados == PERMITIDO
