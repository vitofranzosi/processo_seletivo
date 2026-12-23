"""A declaração de recurso que nasce por Retificação: qualquer das duas respostas (209, FR-11313).

Até a `209` este arquivo fixava a guarda da `048` — a janela que nasce **concede**, e "não admite"
era recusado, porque o marco que calava aceitava recurso sem prazo e negar por Retificação
retirava. O silêncio passou a ser lido como "não cabe", nenhum ato o publica, e a guarda saiu: a
Retificação do Edital publicado em silêncio declara a resposta que for.

O que estes testes fixam é a regra que ficou no lugar dela: o conteúdo que o ato produz tem de ter
resposta em todo marco (FR-11312), e a que nasce pode ser qualquer das duas.
"""

from copy import deepcopy

import pytest

from processo_seletivo.editais.domain.validation import (
    RECURSO_SEM_RESPOSTA,
    _coerencia_da_janela_recursal,
)
from processo_seletivo.publicacoes.domain import changes
from processo_seletivo.publicacoes.domain.changes import apply_changes

PERFIL = "11111111-1111-4111-8111-111111111111"
MARCO = "22222222-2222-4222-8222-222222222222"
CAMINHO = f"/profiles/id={PERFIL}/classificationMilestones/id={MARCO}"
CONCEDE = {"admits": True, "durationDays": 3, "unit": "DIAS_CORRIDOS"}
NAO_ADMITE = {"admits": False, "durationDays": None, "unit": "DIAS_CORRIDOS"}


def conteudo(janela=None, **marco):
    return {
        "profiles": [
            {
                "id": PERFIL,
                "code": "P1",
                "classificationMilestones": [
                    {"id": MARCO, "code": "M1", "appealWindow": janela, **marco}
                ],
            }
        ]
    }


def nascer(base, janela):
    resultado, _ = apply_changes(
        base,
        [{"targetPath": f"{CAMINHO}/appealWindow", "operation": "REPLACE", "newValue": janela}],
        publication_id="teste",
    )
    return resultado


def codigos(snapshot):
    return [achado.code for achado in _coerencia_da_janela_recursal(snapshot)]


@pytest.mark.parametrize("janela", [CONCEDE, NAO_ADMITE], ids=["cabe", "nao-cabe"])
def test_a_declaracao_nasce_com_qualquer_das_duas_respostas(janela):
    """O Edital publicado em silêncio ganha a resposta, e o ato deixa de ser recusado."""
    base = conteudo()
    assert codigos(base) == [RECURSO_SEM_RESPOSTA]

    resultado = nascer(base, janela)

    assert resultado["profiles"][0]["classificationMilestones"][0]["appealWindow"] == janela
    assert codigos(resultado) == []


def test_a_guarda_que_recusava_a_negativa_que_nasce_saiu():
    """Quem a chamava era o ato de Retificação; o nome não existe mais para ser chamado."""
    assert not hasattr(changes, "recusar_janela_que_nasce_sem_recurso")
    assert not hasattr(changes, "RAZAO_DA_JANELA_QUE_NASCE")


def test_a_retificacao_que_apaga_a_resposta_publicada_e_recusada_pelo_conteudo_resultante():
    """A regra é do ato, e não só do Edital (FR-11312): retificar não é um jeito de calar."""
    base = conteudo(CONCEDE)
    resultado = deepcopy(base)
    resultado["profiles"][0]["classificationMilestones"][0]["appealWindow"] = None

    achados = _coerencia_da_janela_recursal(resultado)

    assert [achado.code for achado in achados] == [RECURSO_SEM_RESPOSTA]
    assert achados[0].path == f"{CAMINHO}/appealWindow"


def test_trocar_a_resposta_publicada_continua_sendo_alteracao_de_valor():
    """Alterar a resposta que existia é o que a `026` já admitia (US3, cen. 4)."""
    base = conteudo(CONCEDE)
    assert codigos(nascer(base, NAO_ADMITE)) == []


def test_a_tela_do_nascimento_traduz_a_resposta_marcada():
    """A lista devolve a opção; o conteúdo publica `admits`, e a negativa não leva prazo."""
    from processo_seletivo.interface import retificacao as tela

    assert tela.janela_que_nasce({"admits": tela.CABE_RECURSO, "durationDays": 3}) == {
        "admits": True,
        "durationDays": 3,
    }
    assert tela.janela_que_nasce({"admits": tela.NAO_CABE_RECURSO, "durationDays": 3}) == {
        "admits": False,
        "durationDays": None,
    }
    # O prazo sem resposta é "cabe": era o único campo da tela até a `209`.
    assert tela.janela_que_nasce({"admits": None, "durationDays": 2}) == {
        "admits": True,
        "durationDays": 2,
    }
    # Nada marcado e nada digitado não vira resposta.
    assert tela.janela_que_nasce({"admits": None, "durationDays": None}) == {
        "admits": None,
        "durationDays": None,
    }


def test_o_complemento_do_nascimento_nao_responde_por_ninguem():
    """O complemento trazia `admits: True`: o nascimento concedia sem perguntar. Hoje pergunta."""
    from processo_seletivo.interface import retificacao as tela

    assert tela.complemento_do_nascimento("classificationMilestones", "appealWindow") == {
        "unit": "DIAS_CORRIDOS"
    }
