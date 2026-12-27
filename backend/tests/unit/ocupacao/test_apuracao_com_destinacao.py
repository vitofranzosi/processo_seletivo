"""A conta pura da apuração com a destinação desfeita (155, R-005).

O desfazimento é lido como movimento — a mesma quantidade, no sentido invertido —, e a apuração não
precisou aprender nada para lê-lo: o sentido vem do destino.
"""

from processo_seletivo.ocupacao.domain import apuracao, nomes

CEDIDA = (nomes.MOVIMENTO_REVERSAO, False, 2)
RECEBIDA = (nomes.MOVIMENTO_REVERSAO, True, 2)
# O desfazimento grava origem e destino trocados: na reserva ele chega como recebido.
DESFEITA_NA_RESERVA = (nomes.MOVIMENTO_DESFAZIMENTO, True, 2)
DESFEITA_NA_AMPLA = (nomes.MOVIMENTO_DESFAZIMENTO, False, 2)


def efetivas(publicadas, lidos):
    _, efetivas_, _ = apuracao.apurar(
        publicadas=publicadas,
        progrediram_em_ordem=[],
        habilitadas=set(),
        movimentos_lidos=lidos,
    )
    return efetivas_


class TestODesfazimentoELidoComoMovimento:
    def test_a_reserva_recebe_de_volta_o_que_cedeu(self):
        assert efetivas(2, [CEDIDA]) == 0
        assert efetivas(2, [CEDIDA, DESFEITA_NA_RESERVA]) == 2

    def test_a_ampla_devolve_o_que_recebeu(self):
        assert efetivas(3, [RECEBIDA]) == 5
        assert efetivas(3, [RECEBIDA, DESFEITA_NA_AMPLA]) == 3

    def test_a_soma_do_perfil_nao_muda_em_nenhum_dos_dois_atos(self):
        """FR-6311: a destinação e o desfazimento movem, e nenhum cria ou apaga vaga."""
        antes = efetivas(2, []) + efetivas(3, [])
        destinada = efetivas(2, [CEDIDA]) + efetivas(3, [RECEBIDA])
        desfeita = efetivas(2, [CEDIDA, DESFEITA_NA_RESERVA]) + efetivas(
            3, [RECEBIDA, DESFEITA_NA_AMPLA]
        )

        assert antes == destinada == desfeita == 5

    def test_a_janela_da_ampla_volta_ao_tamanho_publicado(self):
        """Quem ocupa pela ampla usa a mesma conta: o desfazimento estreita a janela outra vez."""
        faixa = ["a1", "a2", "a3", "a4", "a5"]

        assert (
            len(
                apuracao.ocupantes_pela_ampla(
                    progrediram_em_ordem=faixa, publicadas=3, movimentos_lidos=[RECEBIDA]
                )
            )
            == 5
        )
        assert (
            len(
                apuracao.ocupantes_pela_ampla(
                    progrediram_em_ordem=faixa,
                    publicadas=3,
                    movimentos_lidos=[RECEBIDA, DESFEITA_NA_AMPLA],
                )
            )
            == 3
        )
