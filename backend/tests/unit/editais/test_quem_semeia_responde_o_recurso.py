"""Quem semeia Edital responde o recurso de todo marco (209, FR-11340, FR-11342, FR-11343).

A publicação recusa o marco que cala, e três geradores de conteúdo o semeavam: o modelo de
referência do bolsista, o `seed_demo` — que tinha a "ausência" como terceiro cenário, de propósito —
e os cenários de treinamento, que herdam dele. Um gerador que voltasse a calar só seria descoberto
quando alguém rodasse o comando, ou aplicasse o modelo, e o Edital não publicasse.

Sem banco: o que se confere é o conteúdo que cada gerador **produz**, antes de qualquer gravação.
"""

import hashlib
import json

import pytest

from processo_seletivo.editais.domain.perfis import _validar_janela_recursal
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.processos.management.commands import seed_demo
from processo_seletivo.shared.canonical import canonical_sha256
from processo_seletivo.treinamento import construcao

BOLSISTA = "bolsista-por-carta-e-entrevista"
NAO_CABE = {"admits": False, "durationDays": None, "unit": "DIAS_CORRIDOS"}


def marcos_de(perfis):
    return [marco for perfil in perfis for marco in perfil.get("classificationMilestones") or []]


def respondem(marcos):
    assert marcos, "a contraprova: o gerador produz ao menos um marco"
    for marco in marcos:
        _validar_janela_recursal(marco.get("appealWindow"), exigir_a_declaracao=True)
    return True


# ---------------------------------------------------------------------------
# Os modelos de referência (FR-11340, FR-11343)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("chave", [modelo.chave for modelo in catalogo.do_pacote().modelos])
def test_a_versao_atual_de_todo_modelo_responde_o_recurso_em_todo_marco(chave):
    """FR-11343: o modelo que cala gera derivado que não publica — e ninguém vê até aplicá-lo."""
    oferta = catalogo.do_pacote().oferta(chave)

    assert oferta is not None, f"{chave}: a versão atual não é oferecida"
    assert respondem(marcos_de(oferta.conteudo["profiles"]))


def test_o_modelo_do_bolsista_esta_na_versao_2_e_ela_diz_que_nao_cabe():
    """FR-11340: o registro dizia "sem fase de recurso", e o arquivo passou a dizer também."""
    pacote = catalogo.do_pacote()
    modelo = pacote.modelo(BOLSISTA)
    oferta = pacote.oferta(BOLSISTA)

    assert modelo.atual == 2
    assert oferta.versao.numero == 2
    assert [marco["appealWindow"] for marco in marcos_de(oferta.conteudo["profiles"])] == [NAO_CABE]
    assert oferta.arquivo["verificacao"]["perfis"]["P01"]["recurso"] == {
        "admite": False,
        "dias": None,
    }


def test_a_versao_1_do_bolsista_continua_no_catalogo_byte_a_byte():
    """Versão lançada não se edita: a 1 fica como foi lançada, com o marco calado."""
    pacote = catalogo.do_pacote()
    modelo = pacote.modelo(BOLSISTA)
    primeira = modelo.versao(1)
    dados = pacote.bytes_do_arquivo(BOLSISTA, 1)
    arquivo = json.loads(dados)

    assert hashlib.sha256(dados).hexdigest() == primeira.resumo_do_arquivo
    assert canonical_sha256(arquivo["conteudo"]) == primeira.resumo_do_conteudo
    assert [marco["appealWindow"] for marco in marcos_de(arquivo["conteudo"]["profiles"])] == [None]


def test_a_versao_2_do_bolsista_so_difere_da_1_na_resposta_do_recurso():
    """D-007: as identidades, o texto e o Cronograma são os da 1 — a diferença é legível."""
    pacote = catalogo.do_pacote()
    primeira = json.loads(pacote.bytes_do_arquivo(BOLSISTA, 1))
    segunda = json.loads(pacote.bytes_do_arquivo(BOLSISTA, 2))

    marcos_de(primeira["conteudo"]["profiles"])[0]["appealWindow"] = NAO_CABE
    primeira["verificacao"]["perfis"]["P01"]["recurso"] = {"admite": False, "dias": None}

    assert primeira == segunda


# ---------------------------------------------------------------------------
# A demonstração e o treinamento (FR-11342)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("escolha", ["declarada", "negada"])
def test_todo_marco_do_seed_demo_responde_o_recurso(escolha):
    perfis = [*seed_demo.perfis("01", janela_recursal=escolha), *seed_demo.perfil_de_sorteio("01")]

    assert respondem(marcos_de(perfis))


def test_o_seed_demo_mostra_as_duas_respostas_no_mesmo_edital():
    """O marco do cadastro de reserva calava "de propósito"; hoje ele é a segunda resposta."""
    respostas = [marco["appealWindow"]["admits"] for marco in marcos_de(seed_demo.perfis("01"))]

    assert sorted(respostas) == [False, True]


def test_o_seed_demo_nao_oferece_mais_a_ausencia():
    """`--janela-recursal ausente` semeava o marco calado, e o comando quebraria na publicação."""
    from django.core.management.base import CommandParser

    parser = CommandParser()
    seed_demo.Command().add_arguments(parser)
    opcao = next(acao for acao in parser._actions if acao.dest == "janela_recursal")

    assert list(opcao.choices) == ["declarada", "negada"]
    assert seed_demo._janela_do_marco("ausente") == seed_demo._janela_do_marco("declarada")


@pytest.mark.parametrize("janela", ["declarada", "negada"])
def test_todo_marco_dos_cenarios_de_treinamento_responde_o_recurso(janela):
    perfis = [*construcao.perfil_de_notas(janela=janela), *construcao.perfil_de_sorteio()]

    assert respondem(marcos_de(perfis))
