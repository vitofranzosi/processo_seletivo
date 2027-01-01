"""O texto da derivação que cita outro concurso (116, US8, FR-13630–FR-13633).

**O caso é o reaproveitamento.** A cópia deixa para trás o concurso do Edital anterior e traz a
derivação, que é regra; quando a derivação dizia "concurso 5900: …", o Edital novo publicava os dois
números. Aqui a conferência é chamada sobre o conteúdo, sem banco e sem rede.
"""

import copy
import time

import pytest

from processo_seletivo.editais.domain.concurso_no_texto import outro_concurso
from processo_seletivo.editais.domain.regras_usuais_do_sorteio import REGRAS_USUAIS
from processo_seletivo.editais.domain.validation import (
    ATO_DE_RETIFICACAO,
    Severity,
    validate_for_publication,
)
from tests.fixtures.edital import DRAW_METHOD, complete_draft, identidade_do_marco, identificador

NA_PUBLICACAO = "draw_derivation_cites_another_occurrence"
NA_RETIFICACAO = "draw_derivation_cites_another_occurrence_on_retification"
ANTIGO = "concurso 5900: a extração de sábado imediatamente anterior à data publicada"


def _conteudo(derivacao, *, declarado="7777", comum=False):
    rascunho = complete_draft()
    metodo = {**copy.deepcopy(DRAW_METHOD), "occurrence": declarado, "derivation": derivacao}
    if comum:
        rascunho["profiles"][0]["classificationMilestones"][0].pop("drawMethod")
        rascunho["drawMethod"] = metodo
    else:
        rascunho["profiles"][0]["classificationMilestones"][0]["drawMethod"] = metodo
    return rascunho


def _com_segundo_perfil(rascunho):
    segundo = copy.deepcopy(rascunho["profiles"][0])
    segundo["id"] = identificador(401, 7)
    segundo["code"] = "P2"
    segundo["classificationMilestones"][0]["id"] = identidade_do_marco(segundo["id"])
    rascunho["profiles"].append(segundo)
    return rascunho


def _achados(conteudo, **opcoes):
    return [
        item
        for item in validate_for_publication(conteudo, **opcoes)
        if item.code in (NA_PUBLICACAO, NA_RETIFICACAO)
    ]


@pytest.mark.parametrize(
    "texto",
    [
        ANTIGO,
        "Concurso nº 5900 da Loteria Federal.",
        "Concurso 5.900 da Loteria Federal.",
        "O concurso de número 05900.",
        "A extração 5900, a última antes do sorteio.",
        "O concurso da Loteria Federal nº 5900.",
        "O CONCURSO 5900/2026.",
        "Concurso: 5900, de sábado.",
        "O concurso (5900) da Loteria Federal.",
        "O concurso “5900”.",
        "Concurso - 5900.",
        "Concurso — nº 5900.",
        "O concurso n 5900.",
        "O concurso Loteria Federal 5900.",
        "O concurso da Caixa, número 5900.",
        "A 5900ª extração.",
        "O 5.900º concurso da Loteria Federal.",
        "O concurso\n   5900.",
        "Os concursos 5900 e 5901.",
        "O concurso 5900 dia 12/02/2027.",
    ],
)
def test_o_texto_que_cita_outro_concurso_impede(texto):
    (achado,) = _achados(_conteudo(texto))

    assert achado.code == NA_PUBLICACAO
    assert achado.severity == Severity.BLOCKING_ERROR
    assert "cita o concurso 5900" in achado.message


@pytest.mark.parametrize(
    "texto",
    [
        REGRAS_USUAIS["derivation"],
        "Concurso 7777: a primeira extração depois do fim das inscrições.",
        "Concurso 7.777.",
        "Concurso 07777.",
        "A seguinte à do concurso 7776, isto é, o concurso 7777.",
        "A extração de 12/02/2027, a primeira depois das inscrições.",
        "A extração 12/02/2027.",
        "A extração 12.02.2027.",
        "O primeiro concurso de 2027.",
        "O concurso do Edital 123/2026.",
        "Os 5 prêmios do primeiro concurso.",
        # O declarado em qualquer lugar do texto, que é o que a mensagem manda escrever.
        "A extração seguinte à do concurso 6114, ou seja, a de número 7777.",
        "Os concursos 5900 e 7777.",
        "Concurso 5900, substituído pelo 7.777.",
        # Número que não é de concurso.
        "A primeira extração após as inscrições do concurso 123/2026.",
        "O concurso 0123/2026.",
        "O primeiro sorteio do concurso 2027.",
        "A extração 100.000 bilhetes.",
        "O concurso 100 mil.",
        "Na extração, 1200 candidatos.",
    ],
)
def test_o_que_nao_e_outro_concurso_nao_e_acusado(texto):
    assert _achados(_conteudo(texto)) == []


def test_a_referencia_em_prosa_da_demonstracao_e_comparada_pelo_numero():
    assert _achados(_conteudo(ANTIGO, declarado="Concurso 5900")) == []


def test_a_mensagem_diz_os_dois_numeros_e_o_que_fazer():
    (achado,) = _achados(_conteudo(ANTIGO))

    assert achado.message == (
        "O sorteio próprio do marco M1: o texto de «Como o concurso é escolhido» cita o concurso "
        "5900, e o declarado é o 7777. O documento diria os dois. Escreva no texto o 7777, ou tire "
        "o número, na etapa Classificação."
    )
    assert achado.path.endswith("/drawMethod/derivation")


def test_o_metodo_comum_e_acusado_uma_vez():
    (achado,) = _achados(_com_segundo_perfil(_conteudo(ANTIGO, comum=True)))

    assert achado.path == "/drawMethod/derivation"
    assert achado.message.startswith("O sorteio deste Edital: ")


def test_cada_metodo_proprio_tem_o_seu_achado():
    assert len(_achados(_com_segundo_perfil(_conteudo(ANTIGO)))) == 2


def test_sem_concurso_declarado_a_falta_dele_responde_sozinha():
    conteudo = _conteudo(ANTIGO)
    metodo = conteudo["profiles"][0]["classificationMilestones"][0]["drawMethod"]
    metodo.pop("occurrence")
    metodo.pop("occurrenceAt")

    assert _achados(conteudo) == []
    assert any(
        "Falta declarar a extração" in item.message for item in validate_for_publication(conteudo)
    )


def test_a_retificacao_adverte_e_cala_sobre_o_marco_sorteado():
    conteudo = _conteudo(ANTIGO)
    marco = conteudo["profiles"][0]["classificationMilestones"][0]["id"]

    (achado,) = _achados(conteudo, ato=ATO_DE_RETIFICACAO)
    assert (achado.code, achado.severity) == (NA_RETIFICACAO, Severity.WARNING)
    assert "Esta Retificação pode corrigir o texto." in achado.message

    sorteados = frozenset({str(marco)})
    assert _achados(conteudo, ato=ATO_DE_RETIFICACAO, marcos_sorteados=sorteados) == []


def test_ano_solto_nao_e_concurso_e_com_o_sinal_de_numero_e():
    assert _achados(_conteudo("O concurso 2027.")) == []
    assert len(_achados(_conteudo("O concurso nº 2027."))) == 1


@pytest.mark.parametrize("algarismos", [13, 5000])
def test_numero_enorme_nao_e_concurso_e_nao_derruba_a_tela(algarismos):
    """O `int()` do Python recusa texto acima de 4300 algarismos, e a composição respondia 500."""
    assert _achados(_conteudo("concurso " + "9" * algarismos)) == []


def test_texto_muito_longo_se_le_em_tempo_linear():
    """Os espaços repetidos levavam 2,4 s com 20 mil; aqui são dez vezes mais, em fração disso."""
    for miolo in (" ", "-", " - ", "9", "concurso ", "concurso n "):
        inicio = time.perf_counter()
        outro_concurso("concurso" + miolo * 200_000 + "x", "7777")
        assert time.perf_counter() - inicio < 5, repr(miolo)
