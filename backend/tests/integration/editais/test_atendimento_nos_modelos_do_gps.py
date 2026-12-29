"""Cada modelo do GPS diz ao convocado o que o texto dele diz (217, US7, FR-12080, SC-5807).

Que o derivado submete sem impedimento desta spec é da verificação de todo modelo
(`test_modelos_de_referencia.py`); aqui, que a resposta é a do mapa aprovado, e o que muda no texto.
"""

import json
import re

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
TITULOS = "ingresso-por-titulos-com-reserva"
CHAMADA = "chamada-publica-por-sorteio"
CADASTRO = "cadastro-de-reserva-por-titulos-com-reserva-de-vagas"

MAPA = {
    CHAMADA: (ATENDE_PESSOALMENTE, "Entregar os documentos pessoalmente."),
    TITULOS: (NADA_A_FAZER, "Você não precisa fazer nada."),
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


@pytest.mark.parametrize(
    ("chave", "onde"),
    [(SORTEIO, "nesta seção"), (SORTEIO_COM_RESERVA, "na seção sobre a matrícula")],
)
def test_quem_regulariza_e_a_excecao_do_nada_a_fazer(chave, onde):
    """AT-7: o documento diz *nenhuma providência*, e a exceção vem na frase seguinte."""
    (convocacao,) = [s for s in conteudo(chave)["sections"] if s["key"] == "convocacao"]
    assert convocacao["content"].startswith(
        "A exceção é quem for convocado para regularizar a matrícula indeferida"
    )
    assert f"no prazo indicado {onde}." in convocacao["content"]


@pytest.mark.parametrize("chave", [SORTEIO, SORTEIO_COM_RESERVA, TITULOS])
def test_o_comprovante_da_graduacao_tem_para_onde_ir(chave):
    """AT-8 e AT-9: o destino do comprovante, sem a frase que proibia todo envio por e-mail."""
    (inscricao,) = [s for s in conteudo(chave)["sections"] if s["key"] == "inscricao"]
    texto = inscricao["content"]
    assert "após o início do curso, para a Secretaria Acadêmica, pelo e-mail" in texto
    assert "documentos via e-mail" not in texto


#: A remissão pela numeração do edital de referência: "item 5.4", "itens 5.2 e 6", "(5.14)".
REMISSAO_DE_FORA = re.compile(r"\b(?:sub)?ite(?:m|ns)\s+\d|\(\d{1,2}\.\d{1,2}\)", re.IGNORECASE)


@pytest.mark.parametrize("chave", MAPA)
def test_nenhum_modelo_cita_item_do_edital_de_referencia(chave):
    """AT-10: o documento do GPS numera de outro modo, e o número muda com cada Edital derivado."""
    corrido = json.dumps(conteudo(chave), ensure_ascii=False)
    assert REMISSAO_DE_FORA.findall(corrido) == []


@pytest.mark.parametrize("chave", [SORTEIO_COM_RESERVA, TITULOS])
def test_o_candidato_indigena_le_quais_documentos_entrega(chave):
    """AT-11: não entregá-los indefere a autodeclaração, e o texto não dizia quais eram."""
    (secao,) = [s for s in conteudo(chave)["sections"] if s["key"] == "verificacao-autodeclaracao"]
    assert "I. Declaração de sua respectiva comunidade" in secao["content"]
    assert "II. Declaração da Fundação Nacional dos Povos Indígenas (Funai)" in secao["content"]


@pytest.mark.parametrize("chave", MAPA)
def test_nenhum_modelo_contradiz_como_o_portal_recebe_a_inscricao(chave):
    """AT-13: um campo por documento, entrada por código, e nome de arquivo que ninguém confere."""
    lido = conteudo(chave)
    corrido = json.dumps([lido["sections"], lido["documentRequirements"]], ensure_ascii=False)
    for dito in ("Gov.Br", "único arquivo", "arquivo único", "nome do arquivo", "mesmo arquivo"):
        assert dito not in corrido, dito


def test_o_limite_de_especializacoes_simultaneas_e_um_so():
    """AT-13: a alínea e o inciso davam limites diferentes; vale um curso (usuário, 24/12)."""
    corrido = json.dumps(conteudo(SORTEIO_COM_RESERVA)["sections"], ensure_ascii=False)
    assert corrido.count("em mais de um curso de pós-graduação do tipo especialização") == 2
    assert "mais de dois cursos de pós-graduação" not in corrido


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

    def da_versao(modelo, numero):
        versao = modelo.versao(numero)
        assert versao is not None
        return elevar(pacote.arquivo_conferido(modelo, versao)["conteudo"])

    for modelo in pacote.modelos:
        numero = modelo.atual
        if modelo.chave != CHAMADA:
            # Os cinco que escreviam o contato no texto: só as seções, sem ele (238, FR-14018).
            com_a_frase, sem_ela = da_versao(modelo, numero - 1), da_versao(modelo, numero)
            assert {c for c in com_a_frase if com_a_frase[c] != sem_ela[c]} == {"sections"}
            frase = re.compile(r"exclusivamente.{0,40}selecao[\w.]*@")
            assert frase.search(json.dumps(com_a_frase["sections"], ensure_ascii=False))
            assert not frase.search(json.dumps(sem_ela["sections"], ensure_ascii=False))
            numero -= 1
        atual, antes = da_versao(modelo, numero), da_versao(modelo, numero - 1)
        if antes.get("drawMethod"):
            # Os três por sorteio: só a regra da extração, sem o dia da semana (227, FR-12917).
            assert {c for c in antes if antes[c] != atual[c]} == {"drawMethod"}
            metodo, novo = antes["drawMethod"], atual["drawMethod"]
            assert {c for c in metodo if metodo[c] != novo[c]} == {"derivation"}
            continue
        assert {c for c in antes if antes[c] != atual[c]} <= {
            "callVenue",
            "profiles",
            "schedule",
            "documentRequirements",
            "sections",
            # A ordem das Etapas do modelo por títulos (versão 4, decisão 17 da 225).
            *(("stages",) if modelo.chave == TITULOS else ()),
        }
        for velho, novo in zip(antes["profiles"], atual["profiles"], strict=True):
            assert {c for c in velho if velho[c] != novo[c]} <= {
                "callAttendance",
                "callAttendanceEventId",
                "requirements",
            }
