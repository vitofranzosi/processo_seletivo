"""O Evento de publicação cuja data chegou sem o ato dele (225, FR-12751).

Quais Eventos aguardam o ato sai do banco, e a integração o prova
(`tests/integration/divulgacao/test_resultado_proprio_da_etapa.py`); aqui, o que a tela diz deles.
"""

from datetime import timedelta

import pytest
from django.template.loader import render_to_string

from processo_seletivo.divulgacao.application.etapas import eventos_sem_ato
from processo_seletivo.portal import leitura
from processo_seletivo.processos.application.selectors import CANCELADO, EDITAL, Desfecho
from tests.unit.portal.test_cronograma_no_desfecho import AGORA, evento

PASSADO = evento(0, timedelta(days=-3))
CORRENTE = evento(1, timedelta(days=-1), timedelta(days=1))
POR_VIR = evento(2, timedelta(days=5))
CONTEUDO = {"schedule": [PASSADO, CORRENTE, POR_VIR]}
TODOS = frozenset(item["id"] for item in CONTEUDO["schedule"])


def situacoes(sem_ato, desfecho=None):
    eventos = leitura.cronograma(
        CONTEUDO, AGORA, suspensao=None, desfecho=desfecho, sem_ato=sem_ato
    )
    return [item["situacao"] for item in eventos]


def test_a_data_que_chegou_sem_o_ato_aguarda_publicacao():
    aguarda = leitura.AGUARDANDO_PUBLICACAO
    assert situacoes(TODOS) == [aguarda, aguarda, "futuro"]
    assert situacoes(frozenset({PASSADO["id"]})) == [aguarda, "em_curso", "futuro"]


def test_o_evento_sem_vinculo_continua_lendo_so_as_datas():
    assert situacoes(frozenset()) == ["concluido", "em_curso", "futuro"]
    assert eventos_sem_ato("qualquer", CONTEUDO) == frozenset()  # sem consulta


def test_com_o_edital_cancelado_nao_ha_o_que_aguardar():
    desfecho = Desfecho(alcance=EDITAL, operacao=CANCELADO, em=AGORA)
    assert situacoes(TODOS, desfecho) == ["interrompido"] * 3


@pytest.mark.parametrize("sem_ato, esperado", [(frozenset(), ["Evento 1"]), (TODOS, [])])
def test_o_cabecalho_nao_diz_acontecendo_agora_do_que_aguarda(sem_ato, esperado):
    lido = leitura.agora_e_proximo(CONTEUDO, AGORA, suspensao=None, sem_ato=sem_ato)
    assert [item["nome"] for item in lido["em_andamento"]] == esperado
    assert [item["nome"] for item in lido["proximos"]] == ["Evento 2"]


def test_a_linha_diz_em_texto_e_sem_o_sinal_de_concluido():
    eventos = leitura.cronograma(CONTEUDO, AGORA, suspensao=None, sem_ato=TODOS)
    corpo = render_to_string("portal/_cronograma.html", {"cronograma": eventos})
    assert corpo.count("Aguardando publicação") == 2
    assert "✓" not in corpo
    assert "Acontecendo agora" not in corpo
