"""As contas da validade (187, T-013, SC-3104): calendário de data a data e condição derivada."""

from datetime import date, datetime, timedelta

import pytest

from processo_seletivo.divulgacao.domain import validade as v
from processo_seletivo.editais.domain import validade as r
from processo_seletivo.shared.tempo import ZONA


def regra(quantidade=2, unidade=r.ANOS, prorrogacao=r.UMA_UNICA_VEZ, marco=r.RESULTADO_FINAL):
    return r.montar(marco=marco, quantidade=quantidade, unidade=unidade, prorrogacao=prorrogacao)


@pytest.mark.parametrize(
    ("inicio", "meses", "esperado"),
    [
        (date(2027, 3, 15), 12, date(2028, 3, 15)),
        (date(2026, 8, 31), 6, date(2027, 2, 28)),
        (date(2027, 8, 31), 6, date(2028, 2, 29)),  # ano bissexto
        (date(2028, 2, 29), 12, date(2029, 2, 28)),
        (date(2026, 1, 31), 1, date(2026, 2, 28)),
        (date(2026, 12, 15), 1, date(2027, 1, 15)),
        (date(2026, 11, 30), 3, date(2027, 2, 28)),
    ],
)
def test_somar_meses_e_de_data_a_data(inicio, meses, esperado):
    assert v.somar_meses(inicio, meses) == esperado


def test_doze_meses_nao_sao_365_dias():
    # 2028 é bissexto: 365 dias depois de 01/03/2027 seria 29/02/2028, e não 01/03/2028.
    assert v.termino(date(2027, 3, 1), regra(12, r.MESES)) == date(2028, 3, 1)


def test_a_prorrogacao_conta_do_inicio_e_nao_acumula_o_ajuste_de_fim_de_mes():
    seis = regra(6, r.MESES, r.VEZES_NAO_DECLARADAS)
    assert v.termino(date(2026, 8, 31), seis, 0) == date(2027, 2, 28)
    # Somar 6 meses sobre 28/02 daria 28/08; sobre o início, 31/08.
    assert v.termino(date(2026, 8, 31), seis, 1) == date(2027, 8, 31)


def test_o_fim_e_o_ultimo_instante_do_dia_na_zona_institucional():
    fim = v.fim_do_dia(date(2029, 3, 15))
    assert fim.tzinfo is ZONA
    assert (fim.hour, fim.minute, fim.second) == (23, 59, 59)


def test_a_data_do_instante_e_a_da_zona_institucional():
    # 01h00 de 16/03 em UTC é 22h00 de 15/03 em Brasília.
    from datetime import UTC

    assert v.data_institucional(datetime(2029, 3, 16, 1, 0, tzinfo=UTC)) == date(2029, 3, 15)


class TestACondicao:
    agora = datetime(2027, 6, 1, 12, 0, tzinfo=ZONA)

    def test_sem_regra_e_nao_estruturada_e_nunca_ilimitada(self):
        s = v.condicao(regra=None, inicio=None, usadas=0, ha_definitiva=True, agora=self.agora)
        assert s.condicao == v.NAO_ESTRUTURADA
        assert s.termino is None and not s.estruturada

    def test_sem_definitiva_aguarda_o_resultado(self):
        s = v.condicao(regra=regra(), inicio=None, usadas=0, ha_definitiva=False, agora=self.agora)
        assert s.condicao == v.AGUARDANDO_RESULTADO

    def test_com_definitiva_e_sem_inicio_e_pendente(self):
        s = v.condicao(regra=regra(), inicio=None, usadas=0, ha_definitiva=True, agora=self.agora)
        assert s.condicao == v.INICIO_PENDENTE

    def test_vigente_com_termino_dias_e_limite_potencial(self):
        s = v.condicao(
            regra=regra(), inicio=date(2027, 3, 15), usadas=0, ha_definitiva=True, agora=self.agora
        )
        assert s.condicao == v.VIGENTE
        assert s.termino == date(2029, 3, 15)
        assert s.limite_potencial == date(2031, 3, 15)
        assert s.restantes == 1
        assert s.dias_restantes == (date(2029, 3, 15) - date(2027, 6, 1)).days

    def test_expira_no_segundo_seguinte_ao_fim_do_dia(self):
        inicio = date(2027, 3, 15)
        fim = v.fim_do_dia(date(2029, 3, 15))
        no_limite = v.condicao(
            regra=regra(), inicio=inicio, usadas=0, ha_definitiva=True, agora=fim
        )
        depois = v.condicao(
            regra=regra(),
            inicio=inicio,
            usadas=0,
            ha_definitiva=True,
            agora=fim + timedelta(microseconds=1),
        )
        assert no_limite.condicao == v.VIGENTE
        assert depois.condicao == v.EXPIRADA
        assert depois.dias_restantes is None

    def test_proxima_do_fim_com_sessenta_dias(self):
        inicio = date(2027, 3, 15)
        agora = datetime(2029, 1, 14, 9, 0, tzinfo=ZONA)  # 60 dias antes de 15/03/2029
        s = v.condicao(regra=regra(), inicio=inicio, usadas=0, ha_definitiva=True, agora=agora)
        assert s.dias_restantes == 60 and s.proxima_do_fim
        antes = v.condicao(
            regra=regra(),
            inicio=inicio,
            usadas=0,
            ha_definitiva=True,
            agora=agora - timedelta(days=1),
        )
        assert not antes.proxima_do_fim


class TestAsProrrogacoes:
    def test_nao_prevista(self):
        assert v.recusa_da_prorrogacao(regra(prorrogacao=r.NAO_PREVISTA), 0) == (
            "prorrogacao_nao_prevista"
        )
        assert v.restantes(regra(prorrogacao=r.NAO_PREVISTA), 0) == 0

    def test_uma_unica_vez(self):
        assert v.recusa_da_prorrogacao(regra(), 0) is None
        assert v.recusa_da_prorrogacao(regra(), 1) == "prorrogacao_esgotada"
        assert v.restantes(regra(), 1) == 0

    def test_vezes_nao_declaradas_admite_a_primeira_e_nao_presume_as_seguintes(self):
        livre = regra(prorrogacao=r.VEZES_NAO_DECLARADAS)
        assert v.recusa_da_prorrogacao(livre, 0) is None
        assert v.restantes(livre, 0) == 1
        assert v.recusa_da_prorrogacao(livre, 1) == "prorrogacao_sem_definicao_institucional"
        assert v.restantes(livre, 1) is None


class TestAFormaDaRegra:
    def test_bem_formada_nao_tem_problema(self):
        assert r.problemas(regra()) == []
        assert r.problemas(None) == []

    @pytest.mark.parametrize(
        ("mudanca", "campo"),
        [
            ({"anchor": "EDITAL_PUBLICATION"}, "anchor"),
            ({"duration": {"amount": 0, "unit": r.ANOS}}, "amount"),
            ({"duration": {"amount": 11, "unit": r.ANOS}}, "amount"),
            ({"duration": {"amount": 121, "unit": r.MESES}}, "amount"),
            ({"duration": {"amount": True, "unit": r.ANOS}}, "amount"),
            ({"duration": {"amount": 2, "unit": "DAYS"}}, "unit"),
            ({"extension": "TWICE"}, "extension"),
        ],
    )
    def test_cada_defeito_aponta_o_campo(self, mudanca, campo):
        assert campo in [c for c, _ in r.problemas({**regra(), **mudanca})]

    @pytest.mark.parametrize(
        ("depois", "concede"),
        [
            (regra(3), True),
            (regra(2, prorrogacao=r.VEZES_NAO_DECLARADAS), True),
            (regra(1), False),
            (regra(2, prorrogacao=r.NAO_PREVISTA), False),
            (regra(24, r.MESES), False),
            (regra(marco=r.HOMOLOGACAO_DO_RESULTADO_FINAL), False),
            (regra(), True),
        ],
    )
    def test_concede(self, depois, concede):
        assert r.concede(regra(), depois) is concede
