"""Cada recusa do sorteio fala os nomes da tela e diz de qual sorteio é (207, FR-11115)."""

import copy
import re

import pytest

from processo_seletivo.editais.domain.nomes_do_sorteio import NOMES, OPCOES
from processo_seletivo.editais.domain.perfis import (
    ProfileValidationError,
    validate_classification_milestones,
    validate_common_draw_method,
)
from processo_seletivo.editais.domain.validation import ATO_DE_PUBLICACAO, validate_for_publication
from tests.fixtures.edital import DRAW_METHOD, complete_draft

IDENTIFICADORES = re.compile(
    r"\b(algorithm|source|occurrence\w*|derivation|normalization|substitutionRule|rule|text"
    r"|qualifyingStageId|drawMethod)\b|`|"
    + "|".join(valor for opcoes in OPCOES.values() for valor in opcoes)
)


def _sem(campo):
    metodo = copy.deepcopy(DRAW_METHOD)
    chave, _, parte = campo.partition("/")
    if parte:
        metodo[chave][parte] = ""
    else:
        metodo[chave] = ""
    return metodo


CAMPOS = [campo for campo in NOMES if campo != "qualifyingStageId"]


def _recusa_do_marco(metodo):
    marco = copy.deepcopy(complete_draft()["profiles"][0]["classificationMilestones"][0])
    marco.update({"code": "SORT", "drawMethod": metodo, "orderProduction": "POR_SORTEIO"})
    with pytest.raises(ProfileValidationError) as recusa:
        validate_classification_milestones([marco])
    return str(recusa.value)


@pytest.mark.parametrize("campo", CAMPOS)
def test_a_falta_nomeia_o_campo_da_tela(campo):
    with pytest.raises(ProfileValidationError) as recusa:
        validate_common_draw_method(_sem(campo))

    assert f"Falta «{NOMES[campo]}»" in str(recusa.value)
    assert not IDENTIFICADORES.search(str(recusa.value))


@pytest.mark.parametrize("campo", CAMPOS)
def test_no_marco_a_recusa_diz_que_fala_do_sorteio_proprio_dele(campo):
    """FR-11116."""
    dita = _recusa_do_marco(_sem(campo))

    assert dita.startswith("Sorteio próprio do marco SORT: ")
    assert not IDENTIFICADORES.search(dita)


@pytest.mark.parametrize(
    "campo", ["algorithm", "source", "normalization/rule", "substitutionRule/rule"]
)
def test_valor_fora_da_lista_e_recusado_pelo_nome_do_campo(campo):
    metodo = copy.deepcopy(DRAW_METHOD)
    chave, _, parte = campo.partition("/")
    if parte:
        metodo[chave][parte] = "INVENTADO"
    else:
        metodo[chave] = "INVENTADO"

    with pytest.raises(ProfileValidationError) as recusa:
        validate_common_draw_method(metodo)

    assert f"«{NOMES[campo]}»" in str(recusa.value)
    assert not IDENTIFICADORES.search(str(recusa.value))


def test_so_a_etapa_que_habilita_explica_que_criou_um_sorteio_proprio():
    """FR-11117: a recusa dizia faltar o algoritmo, que estava à vista no sorteio do Edital."""
    vazio = {"rule": "", "text": ""}
    dita = _recusa_do_marco(
        {
            **dict.fromkeys(
                ("algorithm", "source", "occurrence", "occurrenceAt", "derivation"), ""
            ),
            "normalization": vazio,
            "substitutionRule": vazio,
            "qualifyingStageId": "11111111-1111-1111-1111-111111111111",
        }
    )

    assert "criou um sorteio próprio" in dita
    assert "deixe todos em branco, inclusive a Etapa" in dita
    assert "Algoritmo" not in dita


def test_a_falta_da_extracao_nao_supoe_de_onde_o_edital_partiu():
    """FR-11118, com o que a `116` manda dizer (FR-3717)."""
    metodo = _sem("occurrence")
    metodo["occurrenceAt"] = ""
    conteudo = complete_draft()
    conteudo["drawMethod"] = metodo

    (achado,) = [
        item
        for item in validate_for_publication(conteudo, ato=ATO_DE_PUBLICACAO)
        if item.code == "common_draw_method_invalid"
    ]

    assert achado.message.startswith("Sorteio deste Edital: Falta declarar a extração")
    assert "eaproveitado" not in achado.message
    assert "Classificação" in achado.message
    assert "calendário oficial" in achado.message
    assert not IDENTIFICADORES.search(achado.message)
