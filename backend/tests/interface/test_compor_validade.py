"""A regra de validade declarada na composição, revista e publicada (187, US1, SC-3100).

**O formulário é reenviado como a tela o devolve**, pelo molde do teto de inscrições: o valor
gravado volta nos campos, e reenviar a etapa sem tocá-los não o perde.
"""

import pytest

from processo_seletivo.editais.domain import validade as r
from processo_seletivo.editais.domain.validation import (
    ATO_DE_PUBLICACAO,
    COMPLEMENTO_DA_VALIDADE_REPETE_PRAZO,
    VALIDADE_INVALIDA,
    _complemento_da_validade_repete_prazo,
    _forma_da_validade,
)
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.infrastructure import pdf
from tests.interface import test_compor_teto_de_inscricoes as teto
from tests.interface.test_compor_teto_de_inscricoes import _url, formulario_da_etapa, reenviar

# As fixtures do teto, reaproveitadas: o mesmo Edital em elaboração e a mesma elaboradora.
em_elaboracao = teto.em_elaboracao
elaboradora = teto.elaboradora

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

BOLSISTA = {
    "validade-forma": r.HOMOLOGACAO_DO_RESULTADO_FINAL,
    "validade-quantidade": "2",
    "validade-unidade": r.ANOS,
    "validade-prorrogacao": r.UMA_UNICA_VEZ,
}


def declarar(client, edital, **campos):
    return reenviar(client, edital, "conteudo", **campos)


class TestAEtapa:
    def test_a_secao_traz_a_regra_e_nasce_nao_estruturada(self, elaboradora, em_elaboracao):
        corpo = elaboradora.get(_url(em_elaboracao, "conteudo")).content.decode()

        inicio = corpo.index('data-secao="prazo-de-validade"')
        fim = corpo.find("data-secao=", inicio + 1)
        secao = corpo[inicio : fim if fim > 0 else len(corpo)]
        assert 'id="validade-do-processo-seletivo"' in secao
        assert "Validade do processo seletivo" in secao
        assert "Contada da publicação da homologação do resultado final" in secao
        assert "Por igual período, sem número de vezes declarado" in secao
        # A forma "não estruturada" é o rádio de valor vazio, e nasce marcada.
        assert 'name="validade-forma" value="" checked' in secao


class TestGravar:
    def test_a_regra_fica_gravada_volta_nos_campos_e_a_previa_e_a_do_documento(
        self, elaboradora, em_elaboracao
    ):
        resposta = declarar(elaboradora, em_elaboracao, **BOLSISTA)

        em_elaboracao.refresh_from_db()
        assert resposta.status_code == 302, resposta.content
        assert em_elaboracao.validade == r.montar(
            marco=r.HOMOLOGACAO_DO_RESULTADO_FINAL,
            quantidade=2,
            unidade=r.ANOS,
            prorrogacao=r.UMA_UNICA_VEZ,
        )
        campos = formulario_da_etapa(elaboradora, em_elaboracao, "conteudo")
        assert {chave: campos[chave] for chave in BOLSISTA} == BOLSISTA
        corpo = elaboradora.get(_url(em_elaboracao, "conteudo")).content.decode()
        assert pdf.clausula_da_validade(em_elaboracao.validade) in corpo
        assert 'id="complemento-da-validade"' in corpo

    def test_reenviar_sem_tocar_preserva_e_a_regra_vai_ao_conteudo(
        self, elaboradora, em_elaboracao
    ):
        declarar(elaboradora, em_elaboracao, **BOLSISTA)

        resposta = reenviar(elaboradora, em_elaboracao, "conteudo")

        em_elaboracao.refresh_from_db()
        assert resposta.status_code == 302, resposta.content
        assert em_elaboracao.validade["extension"] == r.UMA_UNICA_VEZ
        assert edital_snapshot(em_elaboracao)["validity"] == em_elaboracao.validade

    def test_nao_estruturada_ignora_os_outros_campos(self, elaboradora, em_elaboracao):
        declarar(elaboradora, em_elaboracao, **BOLSISTA)

        declarar(elaboradora, em_elaboracao, **{**BOLSISTA, "validade-forma": ""})

        em_elaboracao.refresh_from_db()
        assert em_elaboracao.validade is None
        assert edital_snapshot(em_elaboracao)["validity"] is None

    @pytest.mark.parametrize("etapa", ["cronograma", "inscricao"])
    def test_salvar_outra_etapa_nao_apaga_a_regra(self, elaboradora, em_elaboracao, etapa):
        declarar(elaboradora, em_elaboracao, **BOLSISTA)

        resposta = reenviar(elaboradora, em_elaboracao, etapa)

        em_elaboracao.refresh_from_db()
        assert resposta.status_code == 302, resposta.content
        assert em_elaboracao.validade is not None


class TestRecusar:
    @pytest.mark.parametrize("quantidade", ["0", "-1", "dois", "", "11"])
    def test_prazo_fora_da_regra_e_recusado_sem_gravar(
        self, elaboradora, em_elaboracao, quantidade
    ):
        revisao = em_elaboracao.revision

        resposta = declarar(
            elaboradora, em_elaboracao, **{**BOLSISTA, "validade-quantidade": quantidade}
        )

        em_elaboracao.refresh_from_db()
        assert resposta.status_code == 200
        assert em_elaboracao.validade is None
        assert em_elaboracao.revision == revisao, "a recusa interrompe antes de gravar"
        corpo = resposta.content.decode()
        assert "prazo de validade" in corpo.lower()


class TestAPublicacao:
    regra = r.montar(
        marco=r.RESULTADO_FINAL, quantidade=6, unidade=r.MESES, prorrogacao=r.VEZES_NAO_DECLARADAS
    )

    def _snapshot(self, texto):
        return {
            "validity": self.regra,
            "sections": [
                {"key": "prazo-de-validade", "type": "TEXT", "content": texto, "id": "s1"}
            ],
        }

    @pytest.mark.parametrize(
        "texto", ["A validade será de 06 (seis) meses.", "vale por 2 anos", "1 mês"]
    )
    def test_o_complemento_que_repete_o_prazo_e_advertido(self, texto):
        achados = _complemento_da_validade_repete_prazo(
            self._snapshot(texto), ato=ATO_DE_PUBLICACAO
        )
        assert [a.code for a in achados] == [COMPLEMENTO_DA_VALIDADE_REPETE_PRAZO]
        assert achados[0].severity == "WARNING"

    def test_o_complemento_que_so_fundamenta_nao_e_advertido(self):
        texto = "Conforme artigo 14 da Portaria Capes nº 309, de 27 de setembro de 2024."
        assert (
            _complemento_da_validade_repete_prazo(self._snapshot(texto), ato=ATO_DE_PUBLICACAO)
            == []
        )

    def test_sem_regra_nao_ha_advertencia(self):
        snapshot = {**self._snapshot("6 meses"), "validity": None}
        assert _complemento_da_validade_repete_prazo(snapshot, ato=ATO_DE_PUBLICACAO) == []

    def test_a_regra_pela_metade_impede_a_publicacao(self):
        achados = _forma_da_validade({"validity": {"anchor": r.RESULTADO_FINAL}})
        assert {a.code for a in achados} == {VALIDADE_INVALIDA}
        assert all(a.severity == "BLOCKING_ERROR" for a in achados)
