"""Os dados que o Edital exige no envio: o que cabe neles, e onde se veem depois (278)."""

import re

import pytest
from django.urls import reverse

from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.inscricoes.domain import fatos
from processo_seletivo.inscricoes.models import Inscricao, ValorDeFato
from tests.fixtures.candidato import MARIA, identificar
from tests.integration.inscricoes.test_fatos_congelados import (
    NASCIMENTO,
    OUTRO,
    declarar_fato,
    pronta,
)

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


@pytest.fixture
def revisao(client, api_client, selecao, candidatos_registrados):
    """A inscrição pronta, num Edital que exige uma data e um número, e quem envia a revisão."""
    declarar_fato(api_client, selecao, NASCIMENTO, "NASCIMENTO", "DATA", sufixo="data")
    declarar_fato(api_client, selecao, OUTRO, "MESES", "INTEIRO", sufixo="meses")
    inscricao = pronta(selecao)
    identificar(client, MARIA)
    endereco = reverse("portal:revisao", args=[inscricao.id])

    def enviar(nascimento="1990-05-20", meses="36"):
        return client.post(
            endereco,
            {
                "veracidade": "on",
                "ciencia": "on",
                f"fato-{NASCIMENTO}": nascimento,
                f"fato-{OUTRO}": meses,
            },
        )

    enviar.pagina = lambda: client.get(endereco).content.decode()
    enviar.conferencia = lambda: client.get(
        reverse("portal:inscricao", args=[inscricao.id])
    ).content.decode()
    return enviar


@pytest.mark.parametrize(
    ("digitado", "dito"),
    [
        ({"meses": "-5"}, "Confira Dado MESES: o número não pode ser menor que zero."),
        ({"meses": "99999999999"}, "Confira Dado MESES: o número é grande demais."),
        ({"nascimento": "0200-01-01"}, "Confira Dado NASCIMENTO: a data precisa ser de 1900"),
    ],
    ids=["negativo", "maior que a coluna", "ano 200"],
)
def test_o_valor_impossivel_nao_congela_e_nada_se_perde(revisao, digitado, dito):
    resposta = revisao(**digitado)

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    assert dito in corpo
    assert Inscricao.objects.get().status == Inscricao.Status.RASCUNHO
    assert not ValorDeFato.objects.exists()
    # Corrigir um campo não pode custar o outro, nem as declarações (SC-UX-007).
    for valor in {"nascimento": "1990-05-20", "meses": "36", **digitado}.values():
        assert f'value="{valor}"' in corpo
    assert len(re.findall(r"<input[^>]*checked", corpo)) == 2


def test_a_recusa_fica_registrada_para_o_atendimento(revisao):
    revisao(meses="-5")

    assert TentativaNaoConcluida.objects.latest("pk").motivo == "declared_fact_out_of_range"


@pytest.mark.parametrize(
    "digitado",
    [{"meses": "0"}, {"meses": str(fatos.MAIOR_INTEIRO)}, {"nascimento": "1900-01-01"}],
    ids=["zero", "o maior da coluna", "a primeira data"],
)
def test_os_extremos_valem(revisao, digitado):
    assert revisao(**digitado).status_code == 302
    assert Inscricao.objects.get().status == Inscricao.Status.SUBMETIDA


def test_a_data_futura_passa(revisao):
    """O dado pode ser o de algo que ainda vai acontecer: recusá-la é regra de Edital."""
    assert revisao(nascimento="2040-01-01").status_code == 302


def test_a_pagina_diz_os_limites_e_que_sair_perde(revisao):
    corpo = revisao.pagina()

    assert 'min="0" max="2147483647"' in corpo
    assert 'min="1900-01-01" max="9999-12-31"' in corpo
    assert "será preciso digitá-los de novo" in " ".join(corpo.split())


def test_depois_do_envio_a_conferencia_mostra_o_que_foi_declarado(revisao):
    revisao(nascimento="1990-05-20", meses="36")

    corpo = revisao.conferencia()
    assert "Dados exigidos pelo Edital" in corpo
    assert re.search(r"<dt>Dado NASCIMENTO</dt>\s*<dd>20/05/1990</dd>", corpo)
    assert re.search(r"<dt>Dado MESES</dt>\s*<dd>36</dd>", corpo)


def test_sem_dado_exigido_a_conferencia_nao_fala_deles(client, selecao, candidatos_registrados):
    inscricao = pronta(selecao)
    identificar(client, MARIA)
    client.post(
        reverse("portal:revisao", args=[inscricao.id]), {"veracidade": "on", "ciencia": "on"}
    )

    corpo = client.get(reverse("portal:inscricao", args=[inscricao.id])).content.decode()
    assert "Inscrição enviada" in corpo
    assert "Dados exigidos pelo Edital" not in corpo
