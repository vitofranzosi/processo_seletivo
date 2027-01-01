"""A frase de quem avança soma o que se grava (273, FR-17720, SC-10703), sem banco."""

import re
from itertools import product

import pytest

from processo_seletivo.classificacao.domain import faixa
from processo_seletivo.interface import quem_avanca

PROGREDIU, FORA = "PROGREDIU", "FORA_DA_FAIXA"


def proposta(posicoes, *, alvo, suplentes=0, tipo=faixa.ALVO_DO_QUADRO, etapa="e2", empate=None):
    """A proposta como `calcular_corte` a monta, pelo mesmo cálculo do domínio."""
    dentro, excedentes, primeira, ultima = faixa.calcular(
        list(enumerate(posicoes)),
        alvo=alvo,
        excedente=suplentes,
        desfecho=empate or faixa.EMPATE_ADMITE_EXCEDENTE,
    )
    return {
        "regra": {"targetKind": tipo, "governedStage": etapa},
        "alvo": alvo,
        "excedente": suplentes,
        "itens": [
            {
                "inscricao_id": str(i),
                "posicao": posicao,
                "consequencia": PROGREDIU if i in dentro else FORA,
                "excedente_por_empate": i in excedentes,
                "motivo": "",
            }
            for i, posicao in enumerate(posicoes)
        ],
        "progrediram": len(dentro),
        "primeira_posicao": primeira,
        "ultima_posicao": ultima,
    }


@pytest.mark.parametrize(
    ("quantas", "regra", "frase"),
    [
        (
            [*range(1, 31), 30, 30, 34],
            {"alvo": 20, "suplentes": 10},
            "Avançam 32 pessoas: as 20 vagas da lista, 10 suplentes e 2 a mais pelo empate no "
            "30º lugar.",
        ),
        (range(1, 9), {"alvo": 1}, "Avança 1 pessoa: a única vaga da lista."),
        (
            range(1, 9),
            {"alvo": 3, "suplentes": 1, "tipo": faixa.ALVO_FIXO},
            "Avançam 4 pessoas: 3 pelo número fixo do Edital e 1 suplente.",
        ),
        (
            range(1, 5),
            {"alvo": 2, "suplentes": 10},
            "Avançam todas as 4 pessoas com posição. O Edital permite até 12: as 2 vagas da lista "
            "e 10 suplentes.",
        ),
        (range(1, 3), {"alvo": 2}, "Avançam todas as 2 pessoas com posição: as 2 vagas da lista."),
        (
            [1],
            {"alvo": 2},
            "Avança a única pessoa com posição. O Edital permite até 2: as 2 vagas da lista.",
        ),
        ([None], {"alvo": 2}, "Ninguém avança: esta lista não tem ninguém com posição."),
        (
            [1, 2],
            {"alvo": 0},
            "Ninguém avança: o Edital não prevê vaga nem suplente nesta lista.",
        ),
        (
            range(1, 9),
            {"alvo": 2, "etapa": "NONE"},
            "Podem ser convocadas 2 pessoas: as 2 vagas da lista.",
        ),
    ],
)
def test_a_frase(quantas, regra, frase):
    assert quem_avanca.frase(proposta(list(quantas), **regra)) == frase


def _soma(texto):
    parcelas = texto.split(": ", 1)[1]
    parcelas = re.sub(r"\d+º lugar", "", parcelas).replace("a única vaga", "1 vaga")
    return sum(int(numero) for numero in re.findall(r"\d+", parcelas))


def test_a_soma_fecha_em_todo_alvo_suplente_e_empate():
    """Quando a frase reparte o número, as parcelas dão quem avança — em toda combinação."""
    conferidas = 0
    for pessoas, alvo, suplentes, empatadas, tipo in product(
        range(1, 9), range(0, 5), range(0, 4), range(1, 4), faixa.ESPECIES_DE_ALVO
    ):
        # Um grupo de `empatadas` começando em cada lugar possível.
        for inicio in range(1, pessoas + 1):
            posicoes, lugar = [], 1
            while len(posicoes) < pessoas:
                juntas = empatadas if lugar == inicio else 1
                posicoes += [lugar] * min(juntas, pessoas - len(posicoes))
                lugar += juntas
            lida = proposta(posicoes, alvo=alvo, suplentes=suplentes, tipo=tipo)
            texto = quem_avanca.frase(lida)
            if not lida["progrediram"]:
                assert texto.startswith("Ninguém"), texto
            elif "permite até" in texto:
                assert lida["progrediram"] == pessoas < alvo + suplentes, texto
            else:
                assert _soma(texto) == lida["progrediram"], (posicoes, alvo, suplentes, texto)
                conferidas += 1
    assert conferidas > 1000


def test_chamar_mais_diz_de_onde_a_onde_e_quando_a_conta_difere():
    lida = proposta([1, 2, 3, 3, 5], alvo=3)
    assert quem_avanca.frase_da_chamada(lida, 3) == (
        "4 pessoas a mais, do 1º ao 3º lugar. Você pediu 3, e o Edital leva junto quem empatou no "
        "último lugar."
    )
    assert quem_avanca.frase_da_chamada(proposta([1, 2], alvo=9), 9).endswith(
        "Você pediu 9, e a lista acaba antes."
    )
    assert quem_avanca.frase_da_chamada(proposta([None], alvo=1), 1).startswith("Ninguém mais")


def test_o_empate_no_limite_e_de_todos_os_que_o_dividem():
    """Qual deles "sobrou" depende da leitura; dizer coisas diferentes de iguais seria acaso."""
    lida = proposta([1, 2, 2, 2, 5], alvo=2)

    assert quem_avanca._sobre(lida["itens"]) == dict.fromkeys(
        ["1", "2", "3"], "empatada no último lugar"
    )


def test_o_motivo_gravado_se_le_sem_jargao():
    from processo_seletivo.interface.templatetags.interface_extras import motivo_sem_jargao

    gravado = "Sem pontuação nas Etapas enumeradas: Prova, Títulos."
    assert motivo_sem_jargao(gravado) == "Sem nota em: Prova, Títulos."
    assert motivo_sem_jargao("Reprovada.") == "Reprovada." and motivo_sem_jargao(None) == ""
