"""As regras usuais do sorteio são as dos modelos do GPS, e o domínio as aceita (207, FR-11150).

A sugestão mora numa constante, e não é lida do catálogo: estes casos são o que impede as duas de
divergirem em silêncio quando um modelo por sorteio ganhar versão nova.
"""

import json
from pathlib import Path

from processo_seletivo.editais.domain.regras_usuais_do_sorteio import REGRAS_USUAIS
from processo_seletivo.interface import forms

MODELOS = Path(forms.__file__).parents[1] / "editais/referencia/modelos"


def _metodos_dos_modelos():
    for pasta in sorted(MODELOS.iterdir()):
        versoes = sorted(pasta.glob("v*.json"), key=lambda v: int(v.stem[1:]))
        if versoes:
            metodo = json.loads(versoes[-1].read_text())["conteudo"].get("drawMethod")
            if metodo:
                yield pasta.name, metodo


def test_sao_as_mesmas_da_versao_atual_de_todo_modelo_por_sorteio():
    modelos = dict(_metodos_dos_modelos())

    assert len(modelos) >= 3
    for chave, metodo in modelos.items():
        assert metodo == REGRAS_USUAIS, chave


def test_cada_regra_esta_na_lista_que_o_sistema_executa():
    opcoes = {
        campo: {valor for valor, _ in lista} for campo, lista in forms.opcoes_do_metodo().items()
    }

    assert REGRAS_USUAIS["algorithm"] in opcoes["drawMethod/algorithm"]
    assert REGRAS_USUAIS["source"] in opcoes["drawMethod/source"]
    assert REGRAS_USUAIS["normalization"]["rule"] in opcoes["drawMethod/normalization/rule"]
    assert REGRAS_USUAIS["substitutionRule"]["rule"] in opcoes["drawMethod/substitutionRule/rule"]


def test_a_extracao_nao_e_sugerida():
    """O dia e o concurso são de cada certame (202)."""
    assert not {"occurrence", "occurrenceAt"} & set(REGRAS_USUAIS)
