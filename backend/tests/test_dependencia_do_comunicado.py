"""Ninguém lê o comunicado, salvo a apresentação e a trilha: prova de import (192, FR-9402).

**A fronteira do efeito é por construção** (SC-3208). O comunicado não produz efeito porque
nenhuma regra, leitura de estado ou ato de domínio o lê: só as telas da gestão, o portal, o
relatório, o histórico e a trilha. Este guardião faz disso uma regra de uma linha (T-001,
T-014): todo módulo de `processo_seletivo/` que importe `processo_seletivo.comunicados` está na
lista permitida, e nenhum outro — inclusive pelo import tardio, dentro de função, que a varredura
por AST alcança.

**A lista não pode aprovar em silêncio.** Uma entrada renomeada deixaria de valer sem que nada
acusasse; por isso a prova de alcance confere que cada entrada existe, e que a varredura encontra
os leitores que existem.
"""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PACOTE = RAIZ / "processo_seletivo"

PERMITIDOS = (
    # O próprio app.
    "processo_seletivo/comunicados/",
    # As telas da gestão: o módulo próprio, e o Centro do Edital, que mostra o bloco do cartão.
    "processo_seletivo/interface/comunicados.py",
    "processo_seletivo/interface/views.py",
    "processo_seletivo/interface/urls.py",
    # O Relatório do Edital (página e PDF) e o relatório da trilha.
    "processo_seletivo/interface/relatorio_do_edital.py",
    "processo_seletivo/interface/relatorio_pdf.py",
    "processo_seletivo/interface/relatorio_trilha.py",
    # A página pública: a lista "Edital e documentos", a página do comunicado e o PDF.
    "processo_seletivo/portal/views.py",
    # A união dos agregados do Edital, que leva os eventos ao Histórico.
    "processo_seletivo/auditoria/selectors.py",
    # Minhas atividades (196, FR-9824, linha 87; autorizado pelo usuário em 18/12/2026): mostra o
    # rascunho a quem pode continuá-lo e leva à tela dele. É apresentação, como o Centro: a linha
    # não entra em regra nenhuma do certame, e a derivação do andamento continua sem ler o
    # comunicado.
    "processo_seletivo/interface/atividades.py",
)


def _importa_o_comunicado(caminho):
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import) and any(
            alias.name.startswith("processo_seletivo.comunicados") for alias in no.names
        ):
            return True
        if isinstance(no, ast.ImportFrom) and no.module:
            if no.module.startswith("processo_seletivo.comunicados"):
                return True
            if no.module == "processo_seletivo" and any(
                alias.name == "comunicados" for alias in no.names
            ):
                return True
    return False


def _relativo(caminho):
    return caminho.relative_to(RAIZ).as_posix()


def _permitido(relativo):
    return any(
        relativo.startswith(entrada) if entrada.endswith("/") else relativo == entrada
        for entrada in PERMITIDOS
    )


def _leitores():
    return {
        _relativo(caminho)
        for caminho in PACOTE.rglob("*.py")
        if "__pycache__" not in caminho.parts and _importa_o_comunicado(caminho)
    }


def test_nenhum_leitor_fora_da_lista_permitida():
    fora = sorted(leitor for leitor in _leitores() if not _permitido(leitor))

    assert fora == [], (
        "estes módulos passaram a ler o comunicado, e o comunicado não pode ter efeito (FR-9402). "
        f"Se é apresentação, acrescente-o à lista com o porquê; se é regra, é defeito: {fora}"
    )


def test_cada_entrada_da_lista_existe():
    for entrada in PERMITIDOS:
        assert (RAIZ / entrada).exists(), f"a entrada {entrada} não existe: renomeada?"


def test_a_varredura_encontra_os_leitores_que_existem():
    """Sem leitor encontrado, a regra aprovaria qualquer coisa: o portal e a gestão leem."""
    leitores = _leitores()

    assert "processo_seletivo/portal/views.py" in leitores
    assert "processo_seletivo/interface/comunicados.py" in leitores
    assert any(leitor.startswith("processo_seletivo/comunicados/") for leitor in leitores)


def test_o_guardiao_enxerga_o_import_tardio(tmp_path):
    sintetico = tmp_path / "regra.py"
    sintetico.write_text(
        "def decidir():\n    from processo_seletivo.comunicados.models import Comunicado\n"
    )

    assert _importa_o_comunicado(sintetico)
