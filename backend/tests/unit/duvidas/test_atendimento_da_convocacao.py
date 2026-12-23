"""A pergunta sobre a convocação diz onde e como se atende, se o Edital declara (217, FR-12025)."""

import copy
from datetime import datetime

from processo_seletivo.duvidas.domain.respostas import responder
from tests.fixtures.corpus import contexto_do_corpus

INSTANTE = datetime.fromisoformat("2026-12-15T12:00:00-03:00")


def perguntar(**do_perfil):
    conteudo = copy.deepcopy(contexto_do_corpus("91", INSTANTE).conteudo)
    evento = conteudo["schedule"][0]
    evento.update(description="Entrega de documentos", location="Campus Serra")
    perfil = conteudo["profiles"][0]
    perfil.update(callForm="PUBLICATION", callAttendanceEventId=evento["id"], **do_perfil)
    conteudo.update(callVenue="OTHER", callVenueAddress="https://x.ifes.edu.br")
    resposta = responder(
        contexto_do_corpus("91", INSTANTE, conteudo_substituto=conteudo),
        "P-10",
        perfil=perfil["code"],
    )
    return resposta.explicacao.conteudo, {r.rotulo: r.conteudo for r in resposta.referencias}


def test_o_lugar_a_forma_e_o_evento_vem_do_edital():
    _, ditos = perguntar(callAttendance="IN_PERSON")
    assert ditos["Onde a convocação é publicada"] == "https://x.ifes.edu.br"
    assert ditos["Como a pessoa convocada atende"] == "pessoalmente"
    assert ditos["Evento em que se atende"] == "Entrega de documentos, em Campus Serra"


def test_o_evento_nao_se_diz_a_quem_nao_o_usa():
    _, ditos = perguntar(callAttendance="NOTHING")
    assert ditos["Como a pessoa convocada atende"] == "não é preciso fazer nada"
    assert "Evento em que se atende" not in ditos


def test_o_silencio_e_dito_e_nada_se_deduz():
    explicacao, ditos = perguntar(callAttendance=None)
    assert "O Edital não declara como a pessoa convocada atende." in explicacao
    assert "Como a pessoa convocada atende" not in ditos
