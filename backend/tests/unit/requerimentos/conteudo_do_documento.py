"""Um requerimento sem banco, para o teste do PDF e para o exemplar do veraPDF (221)."""

from datetime import date
from types import SimpleNamespace

from processo_seletivo.formalizacao.domain.nomes import CAMPOS_FORA_DO_SETOR
from processo_seletivo.requerimentos.domain import rotulos
from tests.fixtures.requerimento import campos_de_exemplo


def requerimento(**ajustes):
    campos = dict.fromkeys(rotulos.ROTULOS, "")
    campos.update(campos_de_exemplo(), data_de_nascimento=date(1990, 3, 14))
    campos["rg_expedido_em"] = date(2015, 6, 1)
    return SimpleNamespace(**{**campos, **ajustes})


def argumentos():
    return {
        "protocolo": "INS-2026-F0002",
        "identificacao": [
            ("Edital", "01/2026"),
            ("Perfil", "Técnico em Logística — Vespertino"),
            ("Nome", "Bernardo Lima"),
            ("Inscrição", "INS-2026-F0002"),
            ("CPF", "111.444.777-35"),
        ],
        "envio": [
            ("Enviado em", "24/12/2026, às 07h39"),
            ("Declaração de veracidade aceita em", "24/12/2026, às 07h39"),
        ],
        "fora": CAMPOS_FORA_DO_SETOR,
    }
