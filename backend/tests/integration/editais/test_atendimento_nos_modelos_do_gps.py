"""Cada modelo do GPS diz ao convocado o que o texto dele diz (217, US7, FR-12080, SC-5807).

Que o derivado submete sem impedimento desta spec é da verificação de todo modelo
(`test_modelos_de_referencia.py`); aqui, que a resposta é a do mapa aprovado, e o que muda no texto.
"""

import json

import pytest

from processo_seletivo.convocacao.application.forma_de_atender import previa_do_edital
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    A_COMISSAO_DIZ,
    ATENDE_PESSOALMENTE,
    LUGAR_GPS,
    NADA_A_FAZER,
)

SORTEIO = "ingresso-por-sorteio-sem-reserva"
SORTEIO_COM_RESERVA = "ingresso-por-sorteio-com-reserva"
CHAMADA = "chamada-publica-por-sorteio"
CADASTRO = "cadastro-de-reserva-por-titulos-com-reserva-de-vagas"

MAPA = {
    CHAMADA: (ATENDE_PESSOALMENTE, "Entregar os documentos pessoalmente."),
    "ingresso-por-titulos-com-reserva": (NADA_A_FAZER, "Você não precisa fazer nada."),
    SORTEIO: (NADA_A_FAZER, "Você não precisa fazer nada."),
    SORTEIO_COM_RESERVA: (NADA_A_FAZER, "Você não precisa fazer nada."),
    CADASTRO: (A_COMISSAO_DIZ, "O que a comissão escrever"),
    "bolsista-por-carta-e-entrevista": (A_COMISSAO_DIZ, "O que a comissão escrever"),
}


def conteudo(chave):
    return catalogo.do_pacote().oferta(chave).conteudo


def documentos(chave):
    return {d["key"]: d for d in conteudo(chave)["documentRequirements"]}


def test_o_mapa_tem_todos_os_modelos_oferecidos():
    assert set(MAPA) == {modelo.chave for modelo in catalogo.do_pacote().modelos}


@pytest.mark.parametrize("chave", MAPA)
def test_a_pagina_diz_o_que_o_mapa_aprovou(chave):
    forma, dito = MAPA[chave]
    lido = conteudo(chave)
    assert lido["callVenue"] == LUGAR_GPS
    for perfil in lido["profiles"]:
        assert perfil["callAttendance"] == forma
        assert dito in previa_do_edital(lido, perfil)


def test_a_chamada_publica_aponta_o_evento_com_o_local_e_nao_pede_o_que_a_pessoa_nao_tem():
    lido = conteudo(CHAMADA)
    previa = previa_do_edital(lido, lido["profiles"][0])
    assert "Onde: Secretaria Acadêmica do Cefor" in previa
    assert not {"requerimento-de-matricula", "termo-de-consentimento-de-tratamento-de-dados"} & set(
        documentos(CHAMADA)
    )


@pytest.mark.parametrize("chave", [SORTEIO, SORTEIO_COM_RESERVA])
def test_a_regularizacao_se_conta_da_publicacao(chave):
    corrido = json.dumps(conteudo(chave)["sections"], ensure_ascii=False)
    assert "contado da publicação, para regularizar" in corrido
    assert "recebimento do e-mail" not in corrido


def test_o_certificado_do_cadastro_aproveita_o_da_inscricao():
    pedidos = documentos(CADASTRO)
    da_inscricao = pedidos["certificado-da-formacao-de-mediadores-na-inscricao"]
    (da_convocacao,) = [d for d in pedidos.values() if d["moment"] == "AT_CALL"]
    assert da_convocacao["reusesRequirementId"] == da_inscricao["id"]
    assert not da_inscricao["required"] and da_convocacao["requiredWhen"] is None


def test_a_versao_anterior_fica_e_so_muda_o_que_o_registro_diz():
    """FR-12080: o que não está na lista de mudanças é idêntico, inclusive as identidades."""
    from processo_seletivo.publicacoes.domain.elevacao import elevar

    pacote = catalogo.do_pacote()
    for modelo in pacote.modelos:
        atual = conteudo(modelo.chave)
        anterior = modelo.versao(modelo.atual - 1)
        assert anterior is not None
        antes = elevar(pacote.arquivo_conferido(modelo, anterior)["conteudo"])
        assert {c for c in antes if antes[c] != atual[c]} <= {
            "callVenue",
            "profiles",
            "documentRequirements",
            "sections",
        }
        for velho, novo in zip(antes["profiles"], atual["profiles"], strict=True):
            assert {c for c in velho if velho[c] != novo[c]} <= {
                "callAttendance",
                "callAttendanceEventId",
            }
