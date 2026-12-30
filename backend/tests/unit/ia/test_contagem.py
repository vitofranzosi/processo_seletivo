"""Contar antes de enviar: o tokenizer do sistema e a estimativa (252, FR-15631, FR-15632)."""

import pytest

from processo_seletivo.ia.infrastructure import contagem

TEXTO = [{"role": "user", "content": "O candidato deverá enviar o documento até as 23h59. " * 200}]


def test_a_estimativa_conta_a_mais_e_nunca_a_menos():
    contador = contagem.Contador(proporcao=0.31)
    bytes_do_texto = len(TEXTO[0]["content"].encode("utf-8"))
    assert contador.estimada
    assert contador.contar(TEXTO) >= bytes_do_texto * 0.31 * 1.15
    # O serviço que leu 15% a menos por token do que a proporção previa ainda não é corte.
    assert contador.texto(TEXTO[0]["content"]) * (1 - contador.tolerancia) <= (
        bytes_do_texto * 0.31 * 0.85 + 1
    )


def test_o_tokenizer_conta_exato_e_soma_o_molde():
    pytest.importorskip("tokenizers")
    contador = contagem.Contador(tokenizer="qwen3.8-27b", por_chamada=5, por_mensagem=3)
    exatos = contagem.contar_com("qwen3.8-27b", TEXTO[0]["content"])
    assert contador.contar(TEXTO) == exatos + 5 + 3
    assert contador.tolerancia == contagem.TOLERANCIA


LONGO = [{"role": "user", "content": TEXTO[0]["content"] * 15}]


def _provas(proporcao=1.0, acrescimo=0):
    """O que diria um serviço que conta `proporcao` do que o Qwen conta, mais o fixo da chamada."""
    return [
        (
            texto,
            round(contagem.contar_com("qwen3.8-27b", texto[0]["content"]) * proporcao) + acrescimo,
        )
        for texto in (TEXTO, LONGO)
    ]


@pytest.mark.parametrize("acrescimo", [0, 20, 300, 1500])
def test_o_tokenizer_certo_e_reconhecido_e_o_errado_nao(acrescimo):
    pytest.importorskip("tokenizers")
    exatos = contagem.contar_com("qwen3.8-27b", LONGO[0]["content"])
    assert contagem.reconhecer(*_provas(acrescimo=acrescimo)) == (
        "qwen3.8-27b",
        exatos,
        acrescimo,
    )
    assert contagem.reconhecer(*_provas(1.2, acrescimo)) == ("", 0, 0)


@pytest.mark.parametrize("proporcao", [0.971, 0.98, 1.015, 1.029])
def test_um_vocabulario_parecido_nao_passa_pelo_certo(proporcao):
    """Com 3% de folga ele passava, e toda resposta num Edital menor saía como cortada."""
    pytest.importorskip("tokenizers")
    assert contagem.reconhecer(*_provas(proporcao, 40)) == ("", 0, 0)


def test_sem_a_biblioteca_nada_se_reconhece(monkeypatch):
    monkeypatch.setattr(contagem, "find_spec", lambda nome: None)
    assert contagem.disponiveis() == ()
    assert contagem.reconhecer((TEXTO, 1000), (LONGO, 15000)) == ("", 0, 0)


def test_tokenizer_desconhecido_diz_o_que_falta():
    with pytest.raises(contagem.SemTokenizer):
        contagem.contar_com("inexistente", "x")
