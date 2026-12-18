"""Toda data da derivação diz de onde vem (196, T003, R-008, FR-9837).

`ate` misturava sete significados, e quem a mostrava adivinhava pela natureza. Este guardião lê o
código, e não um cenário: uma emissão nova com `ate=` e sem `origem=` reprova aqui, antes de
alguma tela mostrar uma data sem dizer de quem ela é.
"""

import ast
from pathlib import Path

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at

FONTES = [Path(a.__file__), Path(at.__file__)]


def _emissoes_com_data(caminho):
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    for no in ast.walk(arvore):
        if not isinstance(no, ast.Call):
            continue
        nomes = {kw.arg for kw in no.keywords if kw.arg}
        if "ate" in nomes:
            yield no.lineno, "origem" in nomes or any(kw.arg is None for kw in no.keywords)


def test_toda_emissao_com_data_diz_a_origem():
    sem_origem = [
        f"{caminho.name}:{linha}"
        for caminho in FONTES
        for linha, tem in _emissoes_com_data(caminho)
        if not tem
    ]
    assert not sem_origem, f"emissão com `ate=` e sem `origem=`: {sem_origem}"


def test_as_origens_tem_frase_e_so_duas_vencem():
    origens = {valor for nome, valor in vars(a).items() if nome.startswith("ORIGEM_")}
    assert origens == set(a.FRASES_DA_ORIGEM)
    assert a.ORIGENS_QUE_VENCEM == {a.ORIGEM_PERIODO_DA_ETAPA, a.ORIGEM_PUBLICACAO_PROPRIA}


def test_a_data_da_publicacao_propria_vem_do_vinculo_do_evento():
    from processo_seletivo.editais.domain.cronograma import data_da_publicacao_propria

    conteudo = {
        "schedule": [
            {"id": "1", "startAt": "2026-12-20T10:00:00-03:00", "stageResult": None},
            {
                "id": "2",
                "startAt": "2026-12-22T10:00:00-03:00",
                "endAt": "2026-12-22T18:00:00-03:00",
                "stageResult": {"stageId": "e1", "role": "PRELIMINAR"},
            },
            {
                "id": "3",
                "startAt": "2026-12-30T10:00:00-03:00",
                "status": "CANCELADO",
                "stageResult": {"stageId": "e1", "role": "DEFINITIVA"},
            },
        ]
    }
    prevista = data_da_publicacao_propria(conteudo, "e1", "PRELIMINAR")
    assert prevista is not None and prevista.day == 22 and prevista.hour == 18
    assert data_da_publicacao_propria(conteudo, "e1", "DEFINITIVA") is None
    assert data_da_publicacao_propria(conteudo, "outra", "PRELIMINAR") is None
