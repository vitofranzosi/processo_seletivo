"""O bloco "Sua situação" de um Edital que acabou não promete resultado.

**A regressão.** Com o Edital cancelado, o acompanhamento mostrava o Cronograma interrompido (o
#612) e, no topo da mesma tela, *"Inscrição enviada · O que fazer: Nada por enquanto. O resultado
será publicado conforme o Edital."*. A situação (`portal/situacao.py`) não recebia o desfecho do
Edital, que a view já lia para o Cronograma (achado de 16/12/2026, reproduzido num `seed_demo`).

**A forma é a decisão do produto, de 16/12**: cancelado sem fato registrado vira *"Edital
cancelado"*; o encerrado mantém o rótulo e troca a promessa por *"Nada a fazer."*. Os casos com
classificação, eliminação e convocação estão provados sem banco, em
`tests/unit/portal/test_situacao_no_desfecho_do_edital.py`.

Os atos são praticados pelo command da finalização, como a tela da gestão os pratica.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.portal import situacao
from tests.fixtures.candidato import MARIA, identificar
from tests.integration.portal.test_cronograma_no_desfecho import (
    cancelar,
    data_do_ato,
    encerrar,
    enviada,  # noqa: F401 — a fixture da inscrição enviada, a mesma do Cronograma
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def sua_situacao(client, inscricao):
    identificar(client, MARIA)
    corpo = client.get(reverse("portal:acompanhamento", args=[inscricao.id])).content.decode()
    inicio = corpo.index('<section class="situacao-da-inscricao"')
    trecho = corpo[inicio : corpo.index("</section>", inicio)]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", trecho)).strip()


def test_antes_do_cancelamento_promete_o_resultado(client, enviada):  # noqa: F811
    """O ponto de partida do achado, para que a regressão abaixo não passe no vazio."""
    texto = sua_situacao(client, enviada)

    assert "Inscrição enviada" in texto
    assert situacao.RESULTADO_CONFORME_O_EDITAL in texto


def test_edital_cancelado_nao_promete_resultado(client, enviada, selecao):  # noqa: F811
    cancelar(selecao)

    texto = sua_situacao(client, enviada)

    assert "será publicado" not in texto
    assert "por enquanto" not in texto
    assert "Edital cancelado" in texto
    assert f"O Edital foi cancelado em {data_do_ato(selecao, 'CANCELAR')}." in texto
    assert "Nada a fazer. Com o Edital cancelado, esta seleção não continua." in texto


def test_edital_cancelado_mantem_o_envio_no_porque(client, enviada, selecao):  # noqa: F811
    """O fato da pessoa fica: a data do envio continua dita."""
    cancelar(selecao)

    texto = sua_situacao(client, enviada)

    assert "Inscrição enviada em " in texto
    # O selo é o do ato registrado, e não o relógio do provisório.
    corpo = client.get(reverse("portal:acompanhamento", args=[enviada.id])).content.decode()
    assert 'class="rotulo-da-situacao registrada tom-neutra"' in corpo


def test_edital_encerrado_mantem_o_rotulo_e_tira_a_promessa(client, enviada, selecao):  # noqa: F811
    encerrar(selecao)

    texto = sua_situacao(client, enviada)

    assert "será publicado" not in texto
    assert "Edital cancelado" not in texto
    assert "Inscrição enviada" in texto
    assert f"O Edital foi encerrado em {data_do_ato(selecao, 'ENCERRAR')}." in texto
    assert "O que fazer Nada a fazer." in texto
