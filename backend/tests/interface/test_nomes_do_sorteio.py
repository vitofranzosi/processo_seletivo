"""Um nome por dado do sorteio, em todas as telas (207, FR-11140 a FR-11142, SC-4903).

O usuário decidiu, em 22/12/2026, que os nomes mudam em todas as telas de uma vez. A varredura lê o
que as telas mostram — templates sem comentário e textos do código, sem docstring — e acusa nome
antigo.
"""

import ast
import re
from pathlib import Path

import pytest

from processo_seletivo.editais.domain import nomes_do_sorteio
from processo_seletivo.interface import retificacao
from processo_seletivo.interface.forms import opcoes_do_metodo
from processo_seletivo.publicacoes.domain import alteracoes

RAIZ = Path(__file__).resolve().parents[2] / "processo_seletivo"

ANTIGOS = re.compile(
    r"Ocorrência que fixará|Quando a ocorrência acontece|ocorrência decorre da data"
    r"|[Rr]egra de normalização|[Rr]egra de substituição será|Algoritmo e versão"
    r"|Fonte pública (?:externa )?da semente|Fonte da semente|Método do sorteio comum"
    r"|Normalização, como se publica|Substituição, como se publica|ocorrência faltar"
    r"|Etapa que habilita ao sorteio|[Oo]corrência (?:nova|declarada no Edital|da fonte)"
    r"|[Oo]bserve a nova ocorrência"
)
_COMENTARIO = re.compile(r"\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}|\{#.*?#\}", re.S)

MODULOS = (
    "interface",
    "sorteios",
    "duvidas/domain",
    "publicacoes/domain",
    "editais/domain",
    "editais/application",
    "portal",
)


def _textos(arquivo):
    """As strings do módulo, menos as docstrings."""
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    docstrings = {
        id(no.body[0].value)
        for no in ast.walk(arvore)
        if isinstance(no, ast.Module | ast.ClassDef | ast.FunctionDef)
        and no.body
        and isinstance(no.body[0], ast.Expr)
    }
    for no in ast.walk(arvore):
        if isinstance(no, ast.Constant) and isinstance(no.value, str) and id(no) not in docstrings:
            yield no.value


def test_nenhuma_tela_usa_nome_antigo():
    encontrados = []
    for modulo in MODULOS:
        for template in (RAIZ / modulo).rglob("*.html"):
            limpo = _COMENTARIO.sub(" ", template.read_text(encoding="utf-8"))
            encontrados += [(template.name, a) for a in ANTIGOS.findall(limpo)]
        for codigo in (RAIZ / modulo).rglob("*.py"):
            if "migrations" in codigo.parts:
                continue
            for texto in _textos(codigo):
                encontrados += [(codigo.name, a) for a in ANTIGOS.findall(texto)]

    assert encontrados == []


def test_retificacao_e_o_que_mudou_usam_a_mesma_tabela():
    do_marco = {campo: rotulo for campo, rotulo, _ in retificacao.CAMPOS_DO_METODO}
    do_edital = {campo: rotulo for campo, rotulo, _ in retificacao.CAMPOS_DO_METODO_COMUM}
    esperados = {f"drawMethod/{campo}": nome for campo, nome in nomes_do_sorteio.NOMES.items()}

    assert do_marco == esperados
    assert do_edital == {c: n for c, n in esperados.items() if "qualifying" not in c}
    assert alteracoes.CAMPOS["classificationMilestones"].items() >= do_marco.items()
    assert alteracoes.CAMPOS_DO_EDITAL.items() >= do_edital.items()


@pytest.mark.parametrize("campo", ["normalization/rule", "substitutionRule/rule"])
def test_as_opcoes_fechadas_nao_mostram_o_identificador(campo):
    """A Retificação mostrava `DIGITOS_EM_SEQUENCIA`; toda opção publicada tem rótulo."""
    for valor, rotulo in opcoes_do_metodo()[f"drawMethod/{campo}"]:
        assert rotulo != valor
