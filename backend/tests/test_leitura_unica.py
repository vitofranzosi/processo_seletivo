"""A memória da página: cada fato lido uma vez, e nada sobrevive à abertura (247, FR-14950)."""

import re
import uuid
from datetime import datetime
from pathlib import Path

import pytest

from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.leitura_unica import leitura_unica, lembrar, uma_vez

RAIZ = Path(__file__).resolve().parent.parent / "processo_seletivo"
#: Quem abre o bloco. Só página de leitura: um comando que lesse daqui decidiria com fato velho.
ABREM = {"apoio/application/pessoa.py", "portal/views.py"}


@pytest.fixture
def contada():
    chamadas = []

    @uma_vez
    def ler(*args, **kwargs):
        chamadas.append((args, kwargs))
        return [{"linha": len(chamadas)}]

    ler.chamadas = chamadas
    return ler


def test_so_as_paginas_da_lista_abrem_a_memoria():
    abrem = {
        str(arquivo.relative_to(RAIZ))
        for arquivo in RAIZ.rglob("*.py")
        if re.search(r"with leitura_unica\(\)", arquivo.read_text(encoding="utf-8"))
    }
    assert abrem == ABREM


def test_fora_do_bloco_le_sempre(contada):
    contada("a")
    contada("a")
    assert len(contada.chamadas) == 2


def test_no_bloco_le_uma_vez_por_argumento_e_esquece_ao_sair(contada):
    with leitura_unica():
        assert contada("a") == contada("a")
        contada("b")
        contada(chave="a")
        assert len(contada.chamadas) == 3
    contada("a")
    with leitura_unica():
        contada("a")
    assert len(contada.chamadas) == 5


def test_o_bloco_dentro_do_bloco_e_a_mesma_pagina(contada):
    with leitura_unica():
        contada("a")
        with leitura_unica():
            contada("a")
        contada("a")
    assert len(contada.chamadas) == 1


def test_o_registro_vale_pela_chave_e_o_texto_nao_se_confunde_com_o_numero(contada):
    chave = uuid.uuid4()
    with leitura_unica():
        contada(Edital(pk=chave))
        contada(Edital(pk=chave))
        contada(Edital(pk=uuid.uuid4()))
        contada(1)
        contada("1")
        contada(True)
    assert len(contada.chamadas) == 5


def test_o_que_nao_se_reconhece_nao_se_adivinha(contada):
    """Um instante ou um conteúdo diferente pode mudar a resposta: a função roda."""
    with leitura_unica():
        for _ in range(2):
            contada(datetime(2026, 12, 30))
            contada({"a": 1})
            contada(Edital(pk=None))
    assert len(contada.chamadas) == 6


def test_quem_altera_a_resposta_nao_altera_a_do_vizinho(contada):
    with leitura_unica():
        contada("a")[0]["linha"] = "mudou"
        contada("a").append("a mais")
        assert contada("a") == [{"linha": 1}]


def test_o_lote_responde_pela_leitura_de_um(contada):
    lembrar(contada, [{"linha": "fora"}], ["a"])
    with leitura_unica():
        lembrar(contada, [{"linha": "lote"}], ["a"])
        assert contada(["a"]) == [{"linha": "lote"}]
        assert contada(("a",)) == [{"linha": "lote"}]
    assert contada(["a"]) == [{"linha": 1}]
