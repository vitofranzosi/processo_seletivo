"""*Como a pessoa atende*, na conferência de convocar (214, FR-11871 a FR-11884).

A gravação e as recusas do comando estão em `integration/convocacao/test_orientacao.py`; aqui, o que
a página pergunta, o que ela já traz e o que ela mostra antes do botão.
"""

import re

import pytest
from django.core import mail
from django.urls import reverse

from processo_seletivo.convocacao.models import (
    Convocacao,
    OrientacaoDeAtendimento,
    PublicacaoDeConvocados,
)
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_POR_MENSAGEM_INDIVIDUAL,
)
from tests.interface.test_conferencia_da_convocacao_215 import (  # noqa: F401
    NO_GPS,
    abrir,
    confirmar,
    daqui_a,
    montar,
    texto,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PRESENCIAL = {
    "orientacao_perguntada": "1",
    "orientacao_tipo": "PRESENCIAL",
    "orientacao_local": "Secretaria do Cefor",
    "orientacao_o_que_levar": "Documento com foto.\r\nHistórico.",
}
NADA = {"orientacao_perguntada": "1", "orientacao_tipo": "NADA_A_FAZER"}


def marcado(resposta):
    achado = re.search(
        r'name="orientacao_tipo" value="(\w*)" checked', resposta.content.decode(), re.S
    )
    return achado.group(1) if achado else None


def convocar_com(client, edital, orientacao, chave="um"):
    conferencia = abrir(client, edital, chave=chave, **orientacao)
    resposta = confirmar(client, edital, conferencia, **NO_GPS)
    assert resposta.status_code == 302, texto(resposta)
    return Convocacao.objects.order_by("-criado_em").first()


def test_sem_resposta_a_pagina_avisa_e_nao_impede(client, montar):  # noqa: F811
    """FR-11878, CA-F3, CA-U8: nada a mais para quem não responde."""
    edital = montar()
    conferencia = abrir(client, edital)
    assert "Ninguém disse como atender: a pessoa lerá o trecho do Edital" in texto(conferencia)
    assert marcado(conferencia) == ""
    assert confirmar(client, edital, conferencia, **NO_GPS).status_code == 302
    assert Convocacao.objects.get().orientacao is None


def test_o_que_se_confere_e_o_que_se_grava_e_se_publica(client, montar):  # noqa: F811
    """FR-11876, FR-11877: o mesmo texto na conferência, no registro e na página pública."""
    edital = montar()
    conferencia = abrir(client, edital, **PRESENCIAL)
    corpo = texto(conferencia)
    assert "O que o candidato lerá" in corpo and "Comparecer pessoalmente" in corpo
    assert "Estes textos ficam públicos" in corpo

    assert confirmar(client, edital, conferencia, **NO_GPS).status_code == 302

    gravada = OrientacaoDeAtendimento.objects.get()
    assert (gravada.tipo, gravada.local) == ("PRESENCIAL", "Secretaria do Cefor")
    ato = PublicacaoDeConvocados.objects.get()
    publica = texto(client.get(reverse("portal:convocados", args=[ato.id])))
    assert "Como atender: Comparecer pessoalmente" in publica
    assert "Onde Secretaria do Cefor" in publica and "Documento com foto. Histórico." in publica


def test_mudado_depois_de_conferido_volta_a_conferencia(client, montar):  # noqa: F811
    """FR-11877."""
    edital = montar()
    conferencia = abrir(client, edital, **PRESENCIAL)
    volta = confirmar(client, edital, conferencia, **NO_GPS, orientacao_local="Sala 12")
    assert volta.status_code == 200 and "Sala 12" in texto(volta)
    assert "O texto mudou desde a prévia" in texto(volta)
    assert not Convocacao.objects.exists()


def test_a_recusa_fica_no_campo_com_o_resto_como_estava(client, montar):  # noqa: F811
    """FR-11875, CA-F5."""
    edital = montar()
    recusada = abrir(client, edital, **PRESENCIAL, orientacao_inicio=daqui_a(days=8))
    corpo = recusada.content.decode()
    assert recusada.status_code == 422
    assert "O início do atendimento é depois do prazo para atender." in corpo
    assert re.search(r'name="orientacao_inicio"[^>]*aria-invalid="true"', corpo)
    assert 'value="Secretaria do Cefor"' in corpo and not Convocacao.objects.exists()


def test_a_proxima_convocacao_traz_a_resposta_da_ultima(client, montar):  # noqa: F811
    """FR-11873, FR-11884."""
    edital = montar()
    convocar_com(client, edital, NADA)
    segunda = abrir(client, edital, chave="dois")
    assert marcado(segunda) == "NADA_A_FAZER"
    corpo = texto(segunda)
    assert "Você não precisa fazer nada" in corpo
    assert "Como na última convocação deste curso" in corpo


def test_na_mensagem_individual_a_orientacao_vai_no_texto(client, montar):  # noqa: F811
    """FR-11876: a conferência mostra a mensagem que sairá, e ela diz onde."""
    edital = montar(forma=FORMA_POR_MENSAGEM_INDIVIDUAL)
    conferencia = abrir(client, edital, **PRESENCIAL)
    assert "O que você precisa fazer: Comparecer pessoalmente." in texto(conferencia)
    mail.outbox.clear()
    assert confirmar(client, edital, conferencia).status_code == 302
    [mensagem] = mail.outbox
    assert "Onde: Secretaria do Cefor" in mensagem.body
    assert "O que levar e as outras instruções estão na sua convocação." in mensagem.body
    assert "a comissão confere o que você enviar" not in mensagem.body


def test_o_campo_do_evento_apagado_fica_apagado(client, montar, monkeypatch):  # noqa: F811
    """FR-11877: a página devolvida assinava o local do Cronograma, e o ato gravava sem ele."""
    from processo_seletivo.convocacao.application import orientacao as aplicacao

    do_evento = {"rotulo": "Entrega", "local": "Secretaria", "inicio": None}
    monkeypatch.setattr(aplicacao, "do_evento", lambda versao, evento_id: do_evento)
    edital = montar()
    conferencia = abrir(
        client,
        edital,
        orientacao_perguntada="1",
        orientacao_tipo="PRESENCIAL",
        orientacao_local="Secretaria",
    )
    volta = confirmar(client, edital, conferencia, **NO_GPS, orientacao_local="")
    assert volta.status_code == 200, "o que se confirma mudou: a página volta"
    assert "Onde Secretaria" not in texto(volta)
    assert "O Cronograma publicado diz outra coisa: Secretaria." in texto(volta)
    assert confirmar(client, edital, volta, **NO_GPS).status_code == 302
    assert OrientacaoDeAtendimento.objects.get().local == ""


def test_data_impossivel_nao_derruba_a_pagina(client, montar):  # noqa: F811
    edital = montar()
    resposta = abrir(client, edital, **PRESENCIAL, orientacao_inicio="2026-02-31T10:00")
    assert resposta.status_code == 200


def test_quem_nao_tem_o_que_fazer_nao_e_esperado_na_conducao(client, montar):  # noqa: F811
    """FR-11882: a condução dizia aguardar a resposta de quem não precisa responder."""
    from tests.fixtures.corte import MARCO

    edital = montar()
    convocar_com(client, edital, NADA)
    conducao = texto(client.get(reverse("interface:convocacao", args=[edital.id, MARCO])))
    assert "a convocação disse à pessoa que ela não precisa fazer nada" in conducao
    assert "Aguardando a resposta do candidato" not in conducao
