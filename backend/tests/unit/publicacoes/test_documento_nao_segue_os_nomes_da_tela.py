"""O documento não muda quando a tela muda de nome (207, FR-11143, SC-4904).

A redação 1 prova o documento já publicado, e lê os rótulos de `CAMPOS_DO_METODO`. Até a `207` a
Revisão e a tela do sorteio liam a mesma posição: renomear ali reescreveria documento antigo.
"""

import copy
from pathlib import Path

from processo_seletivo.editais.domain.perfis import CAMPOS_DO_METODO
from processo_seletivo.publicacoes.infrastructure import pdf
from tests.fixtures.edital import DRAW_METHOD

RAIZ = Path(__file__).resolve().parents[3] / "processo_seletivo"


def test_os_rotulos_da_redacao_1_sao_os_publicados():
    assert list(CAMPOS_DO_METODO) == [
        ("algorithm", "Algoritmo"),
        ("source", "Fonte"),
        ("occurrence", "Ocorrência"),
        ("occurrenceAt", "Quando"),
        ("derivation", "Derivação"),
        ("normalization", "Semente"),
        ("substitutionRule", "Se faltar"),
    ]


def test_a_redacao_vigente_diz_o_sorteio_com_as_palavras_dela():
    metodo = copy.deepcopy(DRAW_METHOD)
    metodo.update({"occurrence": "6139", "occurrenceAt": "2027-01-30T19:00:00-03:00"})
    marco = {"id": "m", "orderProduction": "POR_SORTEIO"}
    perfil = {"id": "p", "classificationMilestones": [marco]}

    abertura, pares = pdf.dados_do_sorteio(
        {"drawMethod": metodo, "profiles": [perfil]}, perfil, marco
    )

    assert abertura.startswith("A ordem será definida a partir do resultado de “6139”, da fonte “")
    assert [rotulo for rotulo, _ in pares] == ["Método", "Qual concurso", "Semente", "Se faltar"]


def test_o_documento_nao_le_a_tabela_das_telas():
    for arquivo in (RAIZ / "publicacoes/infrastructure").rglob("*.py"):
        assert "nomes_do_sorteio" not in arquivo.read_text(encoding="utf-8"), arquivo.name
