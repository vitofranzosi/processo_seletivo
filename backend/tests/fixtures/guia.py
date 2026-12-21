"""Os atalhos do Guia do GPS (203) nos testes.

Funções aqui, fixture no `conftest.py` da pasta, pela regra de `tests/fixtures/corte.py`: a fixture
`catalogo_de_teste` mora em `tests/guia/` e em `tests/interface/`, e as duas chamam esta.
"""

from pathlib import Path

from processo_seletivo.guia import catalogo

DEMONSTRATIVO = Path(__file__).resolve().parents[1] / "guia" / "tutoriais_de_teste.toml"


def usar_o_demonstrativo(monkeypatch):
    """O catálogo passa a ser o demonstrativo, só neste caso; a release segue vazia (FR-10718)."""
    monkeypatch.setattr(catalogo, "ARQUIVO", DEMONSTRATIVO)
    return catalogo.tutoriais()
