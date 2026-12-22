"""O corte sobre a ordem dos grupos: o seguinte completa o número (204, FR-10812 a FR-10815)."""

from decimal import Decimal

import pytest

from processo_seletivo.classificacao.domain import faixa
from processo_seletivo.classificacao.domain.desempate import ordenar

ORDEM = {"g1": 1, "g2": 2, "g3": 3}


def turma(g1=0, g2=0, g3=0, *, iguais_no_g2=False):
    """Cada grupo com notas próprias — e o pior do Grupo 3 melhor que o melhor do Grupo 1."""
    pessoas = []
    for grupo, quantas, topo in (("g1", g1, 60), ("g2", g2, 75), ("g3", g3, 99)):
        for n in range(quantas):
            nota = topo if grupo == "g2" and iguais_no_g2 else topo - Decimal(n) / 10
            pessoas.append(
                {"id": f"{grupo}-{n + 1}", "pontuacao": Decimal(nota), "grupo_id": grupo}
            )
    return pessoas


def cortar(pessoas, **opcoes):
    ordem = ordenar(pessoas, [], precedencia=ORDEM)
    opcoes.setdefault("desfecho", faixa.EMPATE_ESTRITO)
    return faixa.calcular([(item["id"], item["posicao"]) for item in ordem], **opcoes)


def por_grupo(ids):
    return {grupo: sum(1 for i in ids if i.startswith(grupo)) for grupo in ORDEM}


def test_o_14_2026_convoca_os_dois_primeiros_grupos_e_completa_com_o_terceiro():
    """SC-4600: alvo 10; 6, 3 e 20 inscritos; o melhor externo com a maior nota de todas."""
    progrediram, _, _, _ = cortar(turma(6, 3, 20), alvo=10)

    assert por_grupo(progrediram) == {"g1": 6, "g2": 3, "g3": 1}
    assert progrediram[-1] == "g3-1"


def test_com_gente_de_sobra_no_primeiro_grupo_ninguem_mais_entra():
    progrediram, _, _, _ = cortar(turma(15, 5, 5), alvo=10)

    assert por_grupo(progrediram) == {"g1": 10, "g2": 0, "g3": 0}


def test_o_empate_na_ultima_posicao_nao_traz_o_grupo_seguinte():
    progrediram, excedentes, _, _ = cortar(
        turma(8, 4, 5, iguais_no_g2=True), alvo=10, desfecho=faixa.EMPATE_ADMITE_EXCEDENTE
    )

    assert por_grupo(progrediram) == {"g1": 8, "g2": 4, "g3": 0}
    assert all(item.startswith("g2") for item in excedentes)


def test_o_empate_no_corte_estrito_e_recusado_dentro_do_grupo():
    with pytest.raises(faixa.EmpateAtravessaOCorte) as recusa:
        cortar(turma(8, 4, 5, iguais_no_g2=True), alvo=10)

    assert (recusa.value.posicao, recusa.value.quantas) == (9, 4)


def test_o_excedente_e_a_continuacao_seguem_a_mesma_ordem():
    progrediram, _, _, ultima = cortar(turma(2, 2, 3), alvo=2, excedente=1)
    assert progrediram == ["g1-1", "g1-2", "g2-1"]

    seguintes, _, _, _ = cortar(turma(2, 2, 3), alvo=2, desde=ultima)
    assert seguintes == ["g2-2", "g3-1"]
