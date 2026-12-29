"""A situação da inscrição num Edital cancelado ou encerrado, sem banco (achado de 16/12/2026).

O acompanhamento de um Edital cancelado dizia *"Inscrição enviada · Nada por enquanto. O resultado
será publicado conforme o Edital."*. A regra decidida pelo usuário: **o fato da pessoa fica, a
promessa sai**. Cancelado sem fato registrado vira *"Edital cancelado"*; cancelado com fato mantém o
rótulo e perde as frases do que viria; a convocação aberta fica como está; e o encerrado muda só
onde se esperava resultado. O desfecho do Processo não muda nada.

A integração (`tests/integration/portal/test_situacao_no_desfecho_do_edital.py`) prova a tela.
"""

from datetime import UTC, date, datetime

import pytest

from processo_seletivo.convocacao.domain import nomes as convocacao_nomes
from processo_seletivo.divulgacao.application.validade import Leitura
from processo_seletivo.divulgacao.domain import validade as conta
from processo_seletivo.editais.domain import validade as regra_da_validade
from processo_seletivo.portal import situacao
from processo_seletivo.portal.passo_da_etapa import FALTA
from processo_seletivo.processos.application.selectors import (
    CANCELADO,
    EDITAL,
    ENCERRADO,
    PROCESSO,
    Desfecho,
)
from tests.unit.portal.test_situacao_da_inscricao import (
    INSTANTE,
    calcular,
    cartao,
    convocacao,
    desfecho,
    eliminada,
    inscricao,
    textos,
)
from tests.unit.portal.test_situacao_do_passo import com_passos, passo

EM = datetime(2026, 12, 16, 15, 0, tzinfo=UTC)
DO_EDITAL_CANCELADO = Desfecho(alcance=EDITAL, operacao=CANCELADO, em=EM)
DO_EDITAL_ENCERRADO = Desfecho(alcance=EDITAL, operacao=ENCERRADO, em=EM)
CANCELADO_EM = "O Edital foi cancelado em 16/12/2026."
ENCERRADO_EM = "O Edital foi encerrado em 16/12/2026."
EM_CURSO = convocacao_nomes.CONVOCADO_PRAZO_EM_CURSO
# A mesma inscrição nas duas contas: os links levam o id dela.
MESMA = inscricao()
ALVO = {"tipo": "publicacao", "id": 1, "rotulo": "Classificação final", "fecha_em": INSTANTE}


def publicada(situacao_no_ato, natureza="DEFINITIVA"):
    return {
        "natureza": natureza,
        "situacao": situacao_no_ato,
        "publicado_em": INSTANTE,
        "etapa_id": "",
        "link": "/ato",
    }


def tudo(resultado):
    """Tudo o que o bloco diz, para provar o que **não** diz."""
    acao = resultado.o_que_fazer
    return " ".join(
        [
            resultado.rotulo,
            textos(resultado),
            acao.principal,
            acao.consequencia,
            acao.canal,
            acao.reserva,
            acao.aviso_de_prazo,
        ]
    )


PROMESSAS = (
    "será publicado",
    "por enquanto",
    "Novas chamadas",
    "pode mudar",
    "a seleção continua",
    "As convocações deste Perfil",
    "cadastro reserva",
)


def sem_promessa(resultado):
    texto = tudo(resultado)
    return [frase for frase in PROMESSAS if frase in texto]


class TestCanceladoSemFato:
    def test_inscricao_enviada_vira_edital_cancelado(self):
        resultado = calcular(desfecho_do_edital=DO_EDITAL_CANCELADO)
        assert resultado.codigo == situacao.EDITAL_CANCELADO
        assert resultado.rotulo == "Edital cancelado"
        # Ato registrado, e não espera: o selo é o da confirmação, e não o relógio.
        assert not resultado.provisoria
        assert [linha.texto for linha in resultado.porque] == [
            CANCELADO_EM,
            "Inscrição enviada em 23/09/2026 às 10h00.",
        ]
        assert resultado.o_que_fazer.principal == (
            "Nada a fazer. Com o Edital cancelado, esta seleção não continua."
        )
        assert sem_promessa(resultado) == []

    @pytest.mark.parametrize(
        ("no_ato", "natureza", "fato"),
        [
            (situacao.RECEBIDA_NO_ATO, "DEFINITIVA", "relação de inscrições recebidas"),
            (situacao.ACEITA_NO_ATO, "PRELIMINAR", "aceita na análise das inscrições"),
            (situacao.ACEITA_NO_ATO, "DEFINITIVA", "relação final das inscrições aceitas"),
        ],
    )
    def test_o_ato_das_inscricoes_fica_no_porque_sem_o_que_viria(self, no_ato, natureza, fato):
        resultado = calcular(
            inscricao_publicada=publicada(no_ato, natureza),
            desfecho_do_edital=DO_EDITAL_CANCELADO,
        )
        assert resultado.codigo == situacao.EDITAL_CANCELADO
        assert resultado.porque[0].texto == CANCELADO_EM
        assert fato in textos(resultado)
        # O link ao ato continua: é fato publicado.
        assert any(linha.link == "/ato" for linha in resultado.porque)
        assert sem_promessa(resultado) == []

    def test_o_passo_da_etapa_restrita_nao_e_mais_pendencia(self):
        """As frases do passo ("Falta um passo seu", "a comissão vai informar") anunciavam o
        interrompido."""
        resultado = com_passos(passo(FALTA), desfecho_do_edital=DO_EDITAL_CANCELADO)
        assert resultado.codigo == situacao.EDITAL_CANCELADO
        assert "passo" not in tudo(resultado)
        assert "comissão vai informar" not in tudo(resultado)

    def test_o_recurso_com_prazo_aberto_continua(self):
        """A interposição continua aceita: o prazo é fato, e não promessa."""
        resultado = calcular(recorriveis=[ALVO], desfecho_do_edital=DO_EDITAL_CANCELADO)
        assert resultado.o_que_fazer.recurso == (
            {"rotulo": "Classificação final", "fecha_em": INSTANTE},
        )

    def test_sem_a_data_do_ato_a_frase_sai_sem_data(self):
        """047, FR-775: o que o registro não contém é omitido, e não inventado."""
        sem_data = Desfecho(alcance=EDITAL, operacao=CANCELADO, em=None)
        resultado = calcular(desfecho_do_edital=sem_data)
        assert resultado.porque[0].texto == "O Edital foi cancelado."


class TestCanceladoComFato:
    def test_aguardando_chamada_fica_e_perde_as_chamadas(self):
        resultado = calcular(cartoes=[cartao()], desfecho_do_edital=DO_EDITAL_CANCELADO)
        assert resultado.rotulo == "Aguardando chamada"
        assert not resultado.provisoria
        assert "8º lugar" in textos(resultado)
        assert resultado.porque[-1].texto == CANCELADO_EM
        acao = resultado.o_que_fazer
        assert acao.principal == situacao.NADA_A_FAZER
        assert (acao.consequencia, acao.canal, acao.reserva) == ("", "", "")
        assert sem_promessa(resultado) == []

    def test_aguardando_definitivo_perde_o_pode_mudar(self):
        resultado = calcular(
            cartoes=[cartao(natureza="PRELIMINAR")], desfecho_do_edital=DO_EDITAL_CANCELADO
        )
        assert resultado.rotulo == "Aguardando resultado definitivo"
        assert "no resultado preliminar de Classificação final" in textos(resultado)
        assert situacao.PRELIMINAR_PODE_MUDAR not in textos(resultado)
        assert resultado.porque[-1].texto == CANCELADO_EM
        assert sem_promessa(resultado) == []

    def test_eliminado_fica(self):
        resultado = calcular(
            resultados_das_etapas=[eliminada()], desfecho_do_edital=DO_EDITAL_CANCELADO
        )
        assert resultado.rotulo == "Eliminado"
        assert "Prova didática" in textos(resultado)
        assert resultado.porque[-1].texto == CANCELADO_EM
        assert resultado.o_que_fazer.principal == situacao.NADA_A_FAZER

    def test_nao_classificado_fica(self):
        resultado = calcular(
            cartoes=[cartao(classificada=False, motivo="não atingiu a nota mínima")],
            desfecho_do_edital=DO_EDITAL_CANCELADO,
        )
        assert resultado.rotulo == "Não classificado"
        assert resultado.porque[-1].texto == CANCELADO_EM
        assert resultado.o_que_fazer.principal == situacao.NADA_A_FAZER

    def test_desfecho_da_convocacao_fica(self):
        resultado = calcular(
            convocacao=convocacao(),
            desfecho=desfecho(convocacao_nomes.ACEITE),
            estado=convocacao_nomes.DESFECHADO,
            desfecho_do_edital=DO_EDITAL_CANCELADO,
        )
        assert resultado.rotulo == "Vaga confirmada"
        # O fundamento recolhido continua (156, FR-6400).
        assert resultado.porque[0].fundamento.endswith("Registro da comissão.")
        assert resultado.porque[-1].texto == CANCELADO_EM
        assert resultado.o_que_fazer.principal == "Você não precisa enviar mais nada por aqui."
        assert "ainda não é a matrícula" in resultado.o_que_fazer.aceite

    def test_convocacao_aberta_fica_com_prazo_e_acao(self):
        """O sistema ainda aceita o desfecho dela: tirar o prazo seria decidir o que ninguém
        decidiu."""
        chamada = convocacao()
        sem = calcular(inscricao=MESMA, convocacao=chamada, estado=EM_CURSO)
        com = calcular(
            inscricao=MESMA,
            convocacao=chamada,
            estado=EM_CURSO,
            desfecho_do_edital=DO_EDITAL_CANCELADO,
        )
        assert com.codigo == situacao.CONVOCADO
        assert com.provisoria
        assert com.o_que_fazer == sem.o_que_fazer
        assert [linha.texto for linha in com.porque] == [
            *(linha.texto for linha in sem.porque),
            CANCELADO_EM,
        ]

    def test_convocacao_aberta_perde_a_linha_do_passo(self):
        resultado = com_passos(
            passo(FALTA),
            convocacao=convocacao(),
            estado=EM_CURSO,
            desfecho_do_edital=DO_EDITAL_CANCELADO,
        )
        assert resultado.codigo == situacao.CONVOCADO
        assert "Também falta um passo seu" not in textos(resultado)


class TestEncerrado:
    """O fim regular: muda só onde se esperava resultado."""

    def test_inscricao_enviada_fica_e_perde_a_promessa(self):
        resultado = calcular(desfecho_do_edital=DO_EDITAL_ENCERRADO)
        assert resultado.codigo == situacao.INSCRICAO_ENVIADA
        assert resultado.rotulo == "Inscrição enviada"
        assert not resultado.provisoria
        assert [linha.texto for linha in resultado.porque] == [
            "Inscrição enviada em 23/09/2026 às 10h00.",
            ENCERRADO_EM,
        ]
        assert resultado.o_que_fazer.principal == situacao.NADA_A_FAZER
        assert sem_promessa(resultado) == []

    def test_inscricao_aceita_perde_a_selecao_continua(self):
        resultado = calcular(
            inscricao_publicada=publicada(situacao.ACEITA_NO_ATO),
            desfecho_do_edital=DO_EDITAL_ENCERRADO,
        )
        assert resultado.codigo == situacao.INSCRICAO_ACEITA
        assert resultado.porque[0].texto == (
            "Sua inscrição está na relação final das inscrições aceitas, publicada em 23/09/2026."
        )
        assert sem_promessa(resultado) == []

    def test_inscricao_nao_aceita_no_preliminar_perde_o_pode_mudar(self):
        """A relação final das inscrições aceitas não vem mais: o não aceito no preliminar tem o
        tratamento do aceito no preliminar (achado do code review do #616)."""
        etapa_id = "etapa-da-analise"
        resultado = calcular(
            resultados_das_etapas=[
                {**eliminada(etapa="Análise das inscrições"), "etapa_id": etapa_id}
            ],
            inscricao_publicada={
                **publicada(situacao.NAO_ACEITA_NO_ATO, "PRELIMINAR"),
                "etapa_id": etapa_id,
            },
            desfecho_do_edital=DO_EDITAL_ENCERRADO,
        )
        assert resultado.codigo == situacao.INSCRICAO_NAO_ACEITA_PRELIMINAR
        assert resultado.rotulo == "Inscrição não aceita (resultado preliminar)"
        assert not resultado.provisoria
        assert "não foi aceita na análise das inscrições" in textos(resultado)
        assert situacao.PRELIMINAR_DA_ANALISE_PODE_MUDAR not in textos(resultado)
        assert resultado.porque[-1].texto == ENCERRADO_EM
        assert resultado.o_que_fazer.principal == situacao.NADA_A_FAZER
        assert sem_promessa(resultado) == []

    def test_aguardando_definitivo_perde_o_pode_mudar(self):
        resultado = calcular(
            cartoes=[cartao(natureza="PRELIMINAR")], desfecho_do_edital=DO_EDITAL_ENCERRADO
        )
        assert resultado.rotulo == "Aguardando resultado definitivo"
        assert resultado.porque[-1].texto == ENCERRADO_EM
        assert sem_promessa(resultado) == []

    def test_o_passo_nao_e_mais_pendencia(self):
        resultado = com_passos(passo(FALTA), desfecho_do_edital=DO_EDITAL_ENCERRADO)
        assert resultado.codigo == situacao.INSCRICAO_ENVIADA
        assert resultado.o_que_fazer.principal == situacao.NADA_A_FAZER

    @pytest.mark.parametrize(
        "argumentos",
        [
            {"resultados_das_etapas": [eliminada()]},
            {"convocacao": convocacao(), "estado": EM_CURSO},
            {
                "convocacao": convocacao(),
                "desfecho": desfecho(convocacao_nomes.ACEITE),
                "estado": convocacao_nomes.DESFECHADO,
            },
        ],
        ids=["eliminado", "convocado", "desfecho-da-convocacao"],
    )
    def test_o_resto_fica_como_hoje(self, argumentos):
        """As chamadas do cadastro reserva continuam possíveis dentro da validade (187)."""
        assert calcular(
            inscricao=MESMA, **argumentos, desfecho_do_edital=DO_EDITAL_ENCERRADO
        ) == calcular(inscricao=MESMA, **argumentos)


def lida(inicio, agora=EM):
    """A `Leitura` da validade de um ano, com o início dado (ou pendente, com `None`)."""
    regra = {
        "duration": {"amount": 1, "unit": "YEARS"},
        "anchor": regra_da_validade.HOMOLOGACAO_DO_RESULTADO_FINAL,
        "extension": None,
    }
    return Leitura(
        situacao=conta.condicao(
            regra=regra, inicio=inicio, usadas=0, ha_definitiva=True, agora=agora
        ),
        registro_do_inicio=None,
        prorrogacoes=(),
    )


class TestSuplenteDoEncerrado:
    """225, FR-12753: o rótulo fica, e o porquê diz que o Edital encerrou e até quando."""

    def _suplente(self, validade=None, **extra):
        return calcular(
            inscricao=MESMA,
            cartoes=[cartao()],
            desfecho_do_edital=DO_EDITAL_ENCERRADO,
            validade=validade,
            **extra,
        )

    def test_validade_vigente_diz_ate_quando(self):
        resultado = self._suplente(lida(date(2026, 12, 10)))
        assert resultado.rotulo == "Aguardando chamada"
        assert resultado.provisoria
        assert resultado.porque[-1].texto == (
            f"{ENCERRADO_EM} Você ainda pode ser chamado até 10/12/2027, quando termina a validade "
            "deste processo seletivo."
        )
        # A ação é a de antes: novas chamadas, canal e cadastro reserva.
        assert resultado.o_que_fazer == calcular(inscricao=MESMA, cartoes=[cartao()]).o_que_fazer

    def test_validade_expirada_nao_promete_chamada(self):
        resultado = self._suplente(lida(date(2025, 12, 10)))
        assert resultado.rotulo == "Aguardando chamada"
        assert not resultado.provisoria
        assert "terminou em 10/12/2026, e não há mais novas chamadas" in textos(resultado)
        assert resultado.o_que_fazer.principal == situacao.NADA_A_FAZER
        assert sem_promessa(resultado) == []

    def test_inicio_pendente_diz_a_regra_e_nao_uma_data(self):
        resultado = self._suplente(lida(None))
        assert resultado.porque[-1].texto.startswith(
            f"{ENCERRADO_EM} Você ainda pode ser chamado enquanto durar a validade deste processo "
            "seletivo. Validade: 1 ano a partir da publicação da homologação do resultado final."
        )

    @pytest.mark.parametrize("inicio", [date(2026, 12, 10), None], ids=["vigente", "pendente"])
    def test_com_o_processo_final_nenhum_ramo_promete_chamada(self, inicio):
        resultado = self._suplente(lida(inicio), processo_final=True)
        assert resultado.rotulo == "Aguardando chamada"
        assert not resultado.provisoria
        assert resultado.porque[-1].texto == f"{ENCERRADO_EM} {situacao.SEM_NOVAS_CHAMADAS}"
        assert sem_promessa(resultado) == []
        assert "ainda pode ser chamado" not in textos(resultado)

    def test_o_processo_final_vale_tambem_sem_o_desfecho_do_edital(self):
        """O acervo de antes da exigência dos Editais em estado final."""
        resultado = calcular(inscricao=MESMA, cartoes=[cartao()], processo_final=True)
        assert resultado.porque[-1].texto == situacao.SEM_NOVAS_CHAMADAS
        assert sem_promessa(resultado) == []

    def test_sem_validade_estruturada_so_o_encerramento(self):
        assert self._suplente().porque[-1].texto == ENCERRADO_EM


class TestDesfechoDoProcesso:
    @pytest.mark.parametrize("operacao", [CANCELADO, ENCERRADO])
    @pytest.mark.parametrize(
        "argumentos",
        [{}, {"cartoes": [cartao()]}, {"convocacao": convocacao(), "estado": EM_CURSO}],
        ids=["enviada", "aguardando-chamada", "convocado"],
    )
    def test_nao_muda_a_situacao(self, operacao, argumentos):
        """A mesma regra do recebimento e do Cronograma (047, `Desfecho.do_edital`)."""
        do_processo = Desfecho(alcance=PROCESSO, operacao=operacao, em=EM)
        assert calcular(inscricao=MESMA, **argumentos, desfecho_do_edital=do_processo) == calcular(
            inscricao=MESMA, **argumentos
        )


def test_nenhum_rotulo_novo_afirma_aprovacao():
    proibidos = ("Classificado", "Aprovado", "Dentro das vagas", "atriculado", "ontratado")
    assert not [p for p in proibidos if p in situacao.ROTULOS[situacao.EDITAL_CANCELADO]]
