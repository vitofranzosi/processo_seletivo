"""O quadro do atendimento conhece o que a comissão disse ao convocar (214 sobre a 216).

Quem não tinha nada a fazer não espera ninguém, e quem foi mandado atender por outro meio não tem a
"lista incompleta": tem o que só a comissão pode verificar.
"""

import html
import re
from dataclasses import replace
from datetime import timedelta

import pytest
from django.urls import reverse

from tests.fixtures import jornada_do_convocado as jornada
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def abrir(client, settings, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)

    def _abrir(letra, rota="convocacao", adiantar=None):
        cenario = jornada.montar(letra, fx)
        if adiantar:
            cenario = replace(cenario, adiantar=adiantar)
        c = cenario.convocacao
        args = [cenario.edital.id, c.marco_id] + ([c.id] if rota != "convocacao" else [])
        with cenario.relogio():
            identificar(client, "carlos", ["gestor"])
            corpo = client.get(reverse(f"interface:{rota}", args=args)).content.decode()
        return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", corpo)).split())

    return _abrir


@pytest.mark.parametrize("letra", ["nada-a-fazer", "nada-a-fazer-vencida"])
def test_nada_a_fazer_se_registra_e_ninguem_a_espera(abrir, letra):
    quadro = abrir(letra)
    assert "Registrar desfecho" in quadro and "Aguardando a resposta" not in quadro
    assert "nada a fazer, pela convocação" in quadro
    assert "pronta para confirmação" not in quadro, "nada dela foi recebido nem conferido"


def test_quem_atende_por_outro_meio_se_decide_uma_a_uma(abrir):
    quadro = abrir("orientada-docs", adiantar=timedelta(days=30))
    assert "atendimento por outro meio, por verificar" in quadro
    assert "lista de documentos incompleta" not in quadro and "Lista incompleta" not in quadro


def test_a_pagina_da_pessoa_pergunta_como_atender_na_correcao(abrir):
    assert "O que a pessoa precisa fazer" in abrir("orientada", "convocacao-da-pessoa")
