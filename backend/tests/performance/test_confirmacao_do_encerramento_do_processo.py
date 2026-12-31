"""A advertência do "Encerrar Processo" custa por Edital, e não por inscrição (130, SC-1324, D-007).

**Consultas, e não segundos**, como na `113`: o tempo de relógio oscila na suíte paralela, e a forma
é o que garante o tempo. Uma consulta por inscrição, por convocação ou por recurso seria o defeito
que faria a tela crescer com o certame.

A lista e o detalhe do Processo não pagam nada: a composição só roda na confirmação. Isso se prende
pela ausência da chamada, e não por um número de consultas que mudaria com qualquer outra feature.
"""

from unittest import mock

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from processo_seletivo.interface import encerramento
from processo_seletivo.interface.relatorio_do_edital import leitura_consistente
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.domain import Actor
from tests.fixtures.relatorio import REFERENCIA, em, montar_cenario
from tests.interface.test_auditoria_passagem_da_retificacao import sessao

pytestmark = [pytest.mark.django_db, pytest.mark.performance]

GESTORA = Actor("gabi.gestora", "cefor", frozenset({"processo:encerrar"}))


def consultas(processo):
    with CaptureQueriesContext(connection) as capturadas, leitura_consistente():
        advertencia = encerramento.do_processo(processo, GESTORA, agora=REFERENCIA)
    assert not advertencia.vazia, "a prova precisa de algo em aberto"
    return len(capturadas.captured_queries)


# Medido em 06/11/2026: 145 consultas com um Edital encerrado com convocação aguardando, com 38 e
# com 362 inscrições. Por Edital a mais, 142: a busca dos Editais é uma só, e o resto é a leitura do
# relatório da `099` e da regra da `113`, inteiras, por Edital. É caro, e foi aceito (D-007 da
# `130`): a tela é rara, e o Processo tem poucos Editais. A leitura em lote é da Frente B.
#
# 153 e 150 desde a `153` (FR-6128): as oito consultas da passagem ao setor, por Edital, que vêm do
# relatório da `099` como as demais.
#
# 151 e 148 desde a `155` (FR-6326): a declaração de vaga não preenchida acrescentou uma terceira
# porta à obsolescência da apuração, e as três — efeito, acréscimo e declaração — passaram a ser
# perguntadas numa consulta só por recorte, em vez de uma por porta. Os dois recortes apurados do
# cenário custavam quatro e passaram a custar dois.
#
# 152 e 149 desde a `187` (FR-8944): a regra de validade da versão vigente, uma consulta por Edital,
# que só lê o resto da validade quando há regra — o cenário não a declara. Ler a versão inteira de
# novo custaria duas.
#
# 154 e 151 desde a `193` (FR-9500): a porta de CPF coincidente corre em todo Edital, e não só no
# que declarava a regra da `182`. Uma consulta por recorte apurado — o recorte já pergunta se há
# caso, e os casos só são lidos quando há —, e o cenário apura dois.
#
# 156 e 153 desde a `194` (FR-9661): a suspensão das inscrições aberta, lida nas pendências e no
# relatório de cada Edital — duas consultas por Edital, que não crescem com as inscrições.
#
# 158 e 155 desde a `208` (FR-11234, FR-11236): as renúncias à espera de registro, lidas por
# conjunto uma vez no relatório e outra entre as aptas à formalização — duas por Edital.
#
# 149 e 146 desde a `209` (FR-11324): a advertência do prazo de recurso não declarado saiu — o
# marco que cala é lido como o que nega, e não há recurso que possa chegar depois. Eram a publicação
# vigente e o conteúdo que ela cita, lidos de novo por recorte divulgado; nove consultas por Edital.
#
# 148 e 145 desde a `212`: o relatório não lê mais os sucessores do desfecho à parte.
#
# 153 e 150 desde a `256`: as quatro da confirmação do Edital e a dos atos por divulgar, por Edital.
ORCAMENTO_DE_UM = 153
POR_EDITAL = 150


@pytest.mark.parametrize("escala", [1, 10])
def test_o_numero_de_consultas_nao_cresce_com_as_inscricoes(escala):
    cenario = montar_cenario(escala=escala, final="pendente")
    assert consultas(cenario.processo) == ORCAMENTO_DE_UM


def test_cada_edital_a_mais_custa_o_mesmo():
    cenario = montar_cenario(final="pendente")
    outro = montar_cenario(final="pendente", numero="65")
    Edital.objects.filter(pk=outro.edital.id).update(processo=cenario.processo)
    assert consultas(cenario.processo) == ORCAMENTO_DE_UM + POR_EDITAL


@pytest.mark.usefixtures("seletor_ligado")
def test_a_lista_e_o_detalhe_nao_leem_a_advertencia():
    cenario = montar_cenario(final="pendente")
    cliente = sessao("gabi.gestora", ["gestor"])
    with (
        mock.patch.object(encerramento, "do_processo", side_effect=AssertionError("lida")),
        em(REFERENCIA),
    ):
        for url in (
            reverse("interface:lista"),
            reverse("interface:processo-detalhe", args=[cenario.processo.id]),
        ):
            assert cliente.get(url).status_code == 200
