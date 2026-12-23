"""O degrau 31: os grupos de prioridade, na raiz, no marco e na Etapa (204, FR-10805).

**Conversão sem invenção**: o acervo se lê sem grupos, com todo marco ordenando só pela nota e
nenhuma Etapa comprovando grupo. Há Editais antigos do Ifes cujo texto descreve grupos; o sistema
nunca os leu de lá, e a elevação não passa a ler.
"""

import copy

import pytest

from processo_seletivo.editais.domain import grupos
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256

pytestmark = pytest.mark.contract


def _conteudo(versao, **raiz):
    return {
        "schemaVersion": versao,
        "number": "1",
        "title": "Edital",
        "profiles": [
            {"id": "p", "classificationMilestones": [{"id": "m1"}, {"id": "m2"}]},
            {"id": "q", "classificationMilestones": [{"id": "m3"}]},
        ],
        "schedule": [],
        "stages": [{"id": "e1", "name": "Prova de Títulos"}, {"id": "e2", "name": "Entrevista"}],
        "sections": [],
        "attachments": [],
        "documentRequirements": [],
        **raiz,
    }


@pytest.mark.parametrize("versao", [12, 29, 30])
def test_o_acervo_se_le_sem_grupos_sem_prioridade_e_sem_comprovacao(versao):
    assert SCHEMA_VERSION >= 31

    elevado = elevar(_conteudo(versao))

    assert elevado["priorityGroups"] == []
    marcos = [m for p in elevado["profiles"] for m in p["classificationMilestones"]]
    assert [marco["groupPriority"] for marco in marcos] == [False, False, False]
    assert [etapa["provesPriorityGroup"] for etapa in elevado["stages"]] == [False, False]
    assert not grupos.tem_grupos(elevado)


def test_a_elevacao_nao_toca_no_conteudo_gravado_nem_no_resumo():
    original = _conteudo(30)
    antes, resumo = copy.deepcopy(original), canonical_sha256(original)

    elevar(original)

    assert original == antes
    assert canonical_sha256(original) == resumo


def test_o_que_foi_publicado_com_grupos_atravessa_intacto():
    declarados = [
        {"id": "g1", "position": 1, "name": "Grupo 1", "definition": "Efetivos do campus"},
        {"id": "g2", "position": 2, "name": "Grupo 2", "definition": "Externos"},
    ]
    conteudo = _conteudo(SCHEMA_VERSION, priorityGroups=declarados)
    conteudo["profiles"][0]["classificationMilestones"][0]["groupPriority"] = True
    conteudo["stages"][0]["provesPriorityGroup"] = True

    elevado = elevar(conteudo)

    assert elevado["priorityGroups"] == declarados
    assert elevado["profiles"][0]["classificationMilestones"][0]["groupPriority"] is True
    assert elevado["stages"][0]["provesPriorityGroup"] is True
    assert grupos.etapa_da_comprovacao(elevado)["id"] == "e1"


def test_a_lista_vazia_de_um_edital_nao_e_a_de_outro():
    """Dois conteúdos elevados não dividem a mesma lista: mexer numa cópia não alcança a outra."""
    primeiro, segundo = elevar(_conteudo(30)), elevar(_conteudo(30))

    primeiro["priorityGroups"].append({"id": "g"})

    assert segundo["priorityGroups"] == []
