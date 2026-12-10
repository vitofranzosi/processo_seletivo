"""As contas puras da sequência de convocação (184, `research.md`, conferência 1)."""

from collections import Counter
from itertools import combinations

import pytest

from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.domain import sequencia as conta

AC, PCD, PPIQ = "", "pcd", "ppiq"
SEQ = [AC, PCD, AC, PPIQ, AC]


def _por_recorte(posicoes, sequencia=SEQ):
    return Counter(conta.recorte_da_posicao(sequencia, p) for p in posicoes)


def _historia(*passos, sequencia=SEQ, regra=nomes.RECOMECA):
    """Aplica acréscimos (`+n`) e desfazimentos (`('-', lote, n)`) e devolve as consumidas."""
    lotes, registros = [], []
    for passo in passos:
        if isinstance(passo, int):
            ja = conta.consumidas(registros)
            tomadas = conta.proximas(ja, passo, comprimento=len(sequencia), regra=regra)
            lotes.append({"posicoes": tomadas, "devolvidas": []})
            registros.append((nomes.ACRESCIMO, tomadas))
        else:
            _, indice, n = passo
            lote = lotes[indice]
            volta = conta.devolvidas(lote["posicoes"], lote["devolvidas"], n)
            lote["devolvidas"].extend(volta)
            registros.append((nomes.DESFAZIMENTO, volta))
    return conta.consumidas(registros)


class TestConferencia1:
    def test_acrescimos_sucessivos_dao_a_mesma_reparticao_que_o_unico(self):
        assert _historia(3, 2) == _historia(5) == {1, 2, 3, 4, 5}
        assert _por_recorte(_historia(3, 2)) == Counter({AC: 3, PCD: 1, PPIQ: 1})

    @pytest.mark.parametrize("total", range(1, 11))
    def test_toda_particao_sem_desfazimento_equivale_ao_acrescimo_unico(self, total):
        unico = _por_recorte(_historia(total))
        for cortes in range(1, total):
            for pontos in combinations(range(1, total), cortes):
                partes = [b - a for a, b in zip((0, *pontos), (*pontos, total), strict=True)]
                assert _por_recorte(_historia(*partes)) == unico

    def test_desfazer_o_anterior_devolve_a_posicao_dele(self):
        assert _historia(3, 2, ("-", 0, 1)) == {1, 2, 4, 5}

    def test_desfazer_o_mais_recente_equivale_ao_unico(self):
        assert _historia(3, 2, ("-", 1, 1)) == _historia(4)

    def test_o_liquido_sozinho_nao_determina_a_distribuicao(self):
        outra = [AC, PCD, PPIQ, AC, AC]
        depois = _historia(3, 2, ("-", 0, 1), sequencia=outra)
        assert _por_recorte(depois, outra) == Counter({AC: 3, PCD: 1})
        assert _por_recorte(_historia(4, sequencia=outra), outra) == Counter(
            {AC: 2, PCD: 1, PPIQ: 1}
        )

    def test_a_posicao_devolvida_e_a_primeira_reusada(self):
        assert _historia(3, 2, ("-", 0, 1), 1) == {1, 2, 3, 4, 5}


class TestRegraDeFim:
    def test_recomeca_volta_a_primeira(self):
        assert conta.recorte_da_posicao(SEQ, 6) == AC
        assert conta.recorte_da_posicao(SEQ, 7) == PCD

    def test_encerra_nao_passa_da_ultima(self):
        assert conta.proximas({1, 2, 3, 4}, 3, comprimento=5, regra=nomes.ENCERRA) == [5]
        assert conta.restantes({1, 2, 3, 4}, comprimento=5, regra=nomes.ENCERRA) == 1

    def test_recomeca_nao_tem_restantes(self):
        assert conta.restantes({1}, comprimento=5, regra=nomes.RECOMECA) is None


class TestSubstituicao:
    def test_preservar_as_consumidas_admite_mudar_as_livres(self):
        nova = [AC, PCD, PPIQ, PPIQ, AC]
        assert conta.posicoes_alteradas(SEQ, nova, {1, 2}, regra_nova=nomes.RECOMECA) == []

    def test_mudar_uma_consumida_e_acusado(self):
        nova = [AC, PPIQ, AC]
        assert conta.posicoes_alteradas(SEQ, nova, {1, 2}, regra_nova=nomes.RECOMECA) == [2]

    def test_encerrar_antes_de_uma_consumida_e_acusado(self):
        assert conta.posicoes_alteradas(SEQ, [AC, PCD], {1, 3}, regra_nova=nomes.ENCERRA) == [3]


class TestConflitos:
    def test_quem_entra_na_ampla_com_chamada_na_ppiq_e_conflito(self):
        achados = conta.conflitos(
            {AC: ["a"]},
            {AC: ["a", "c"]},
            {"c": [(PPIQ, conta.PENDENTE)]},
        )
        assert achados == [
            {"inscricao": "c", "recorte": AC, "chamadaEm": PPIQ, "estado": conta.PENDENTE}
        ]

    def test_quem_ja_era_titular_nao_e_conflito_do_ato(self):
        assert conta.conflitos({AC: ["c"]}, {AC: ["c"]}, {"c": [(PPIQ, "pendente")]}) == []

    def test_chamada_no_mesmo_recorte_nao_e_conflito(self):
        assert conta.conflitos({AC: []}, {AC: ["c"]}, {"c": [(AC, "confirmada")]}) == []

    def test_acrescimo_sem_relacao_com_o_caso_passa(self):
        assert conta.conflitos({AC: ["a"]}, {AC: ["a", "b"]}, {"c": [(PPIQ, "pendente")]}) == []
