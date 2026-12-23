"""A cláusula dos grupos diz onde a prioridade vale, e onde não vale (204, FR-10803, FR-10811)."""

import copy

import pytest

from processo_seletivo.editais.domain.grupos import clausula

GERAL = "Quem é de um grupo vem antes de quem é dos grupos seguintes, seja qual for a pontuação"
VAGA = "só se chama alguém de um grupo quando não há mais pessoa"


def _marco(identidade, *, etapas, governa=None, prioridade=True):
    return {
        "id": identidade,
        "stages": etapas,
        "groupPriority": prioridade,
        "cutRule": {
            "targetKind": "FIXED",
            "targetCount": 10,
            "surplusCount": 0,
            "governedStage": governa or "NONE",
        },
    }


def _perfil(codigo, *, entrevista=True, final=True):
    return {
        "id": f"perfil-{codigo}",
        "code": codigo,
        "classificationMilestones": [
            _marco("m1", etapas=["titulos"], governa="entrevista", prioridade=entrevista),
            _marco("m2", etapas=["titulos", "entrevista"], prioridade=final),
        ],
    }


def _conteudo(*perfis):
    return {
        "priorityGroups": [
            {"id": "g1", "position": 1, "name": "Grupo 1", "definition": "Do campus."},
            {"id": "g2", "position": 2, "name": "Grupo 2", "definition": "Externos."},
        ],
        "stages": [
            {"id": "titulos", "name": "Títulos"},
            {"id": "entrevista", "name": "Entrevista"},
        ],
        "profiles": list(perfis),
    }


def _texto(conteudo):
    return " ".join(texto for _, texto in clausula(conteudo))


def test_com_a_prioridade_em_todos_os_marcos_a_frase_e_geral():
    texto = _texto(_conteudo(_perfil("01"), _perfil("02")))
    assert f"{GERAL}. Dentro do mesmo grupo" in texto
    assert "salvo" not in texto


def test_o_marco_sem_prioridade_e_a_excecao_e_a_etapa_sai_nomeada():
    texto = _texto(_conteudo(_perfil("01", entrevista=False)))
    assert (
        f"{GERAL}, salvo na convocação para a Etapa “Entrevista”, que não observa os grupos."
    ) in texto
    assert "Para a Etapa “Entrevista”, são convocadas" not in texto
    assert f"Na convocação para a vaga, {VAGA}" in texto


def test_so_o_perfil_sem_prioridade_e_nomeado_quando_outro_a_observa():
    texto = _texto(_conteudo(_perfil("01"), _perfil("02", entrevista=False)))
    assert "salvo na convocação para a Etapa “Entrevista” no Perfil 02, que não" in texto
    assert "Para a Etapa “Entrevista”, são convocadas, no Perfil 01, 10 pessoas" in texto


@pytest.fixture
def vaga_sem_prioridade():
    """Um marco só, que governa a Entrevista e que nenhum outro lê: a vaga é dele."""
    perfil = _perfil("02", entrevista=False)
    perfil["classificationMilestones"].pop()
    return perfil


def test_o_marco_que_decide_a_vaga_sem_prioridade_nao_a_promete(vaga_sem_prioridade):
    texto = _texto(_conteudo(vaga_sem_prioridade))
    assert "salvo na convocação para a Etapa “Entrevista” e para a vaga, que não" in texto
    assert VAGA not in texto


def test_a_frase_da_vaga_nomeia_os_perfis_que_a_observam(vaga_sem_prioridade):
    texto = _texto(_conteudo(_perfil("01"), vaga_sem_prioridade))
    assert "para a Etapa “Entrevista” no Perfil 02 e para a vaga no Perfil 02, que não" in texto
    assert f"Na convocação para a vaga no Perfil 01, {VAGA}" in texto


def test_sem_grupos_nao_ha_clausula():
    conteudo = copy.deepcopy(_conteudo(_perfil("01", entrevista=False, final=False)))
    conteudo["priorityGroups"] = []
    assert clausula(conteudo) == []
