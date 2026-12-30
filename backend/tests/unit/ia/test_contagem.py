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


def test_o_tokenizer_certo_e_reconhecido_e_o_errado_nao():
    pytest.importorskip("tokenizers")
    exatos = contagem.contar_com("qwen3.8-27b", TEXTO[0]["content"])
    assert contagem.reconhecer(TEXTO, exatos + 20) == ("qwen3.8-27b", exatos)
    assert contagem.reconhecer(TEXTO, round(exatos * 1.2)) == ("", 0)


def test_sem_a_biblioteca_nada_se_reconhece(monkeypatch):
    monkeypatch.setattr(contagem, "find_spec", lambda nome: None)
    assert contagem.disponiveis() == ()
    assert contagem.reconhecer(TEXTO, 1000) == ("", 0)


def test_tokenizer_desconhecido_diz_o_que_falta():
    with pytest.raises(contagem.SemTokenizer):
        contagem.contar_com("inexistente", "x")
