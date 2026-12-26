"""A declaração do concurso que a Caixa pulou, pela tela, até o sorteio (227, FR-12910, SC-6502).

O percurso é o de quem conduz: congelar, observar, receber a recusa que oferece a declaração,
declarar, observar o concurso seguinte e sortear — sem Retificação. A Caixa é a gravada em
03/11/2026; o concurso seguinte é a extração gravada do 6113 com o número e o dia trocados.
"""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.sorteios.models import OcorrenciaDaFonte, Sorteio
from tests.fixtures.caixa_gravada import Servidor, gravada
from tests.fixtures.sorteio import METODO, certame_de_sorteio
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _extracao(numero, em):
    resposta = gravada("6113")
    return {
        **resposta,
        "corpo": {**resposta["corpo"], "numero": numero, "dataApuracao": f"{em:%d/%m/%Y}"},
    }


@pytest.fixture
def certame(gestor, api_client, manager_headers, process_payload, seletor_ligado, caixa, client):
    certame = certame_de_sorteio(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        metodo={**METODO, "source": "Loteria Federal", "occurrence": "6115"},
    )
    identificar(client, "maria", [])
    _postar(client, certame, "publicar-relacao-do-sorteio", {"lista_id": ""})
    # O dia seguinte ao do congelamento: a extração que semeia precisa ser posterior a ele.
    amanha = timezone.localdate() + timedelta(days=1)
    certame["servidor"] = Servidor(
        federal=_extracao(6117, amanha), **{"6116": _extracao(6116, amanha)}
    )
    caixa.pela_rede(certame["servidor"])
    return certame


def _postar(client, certame, rota, dados=None):
    url = reverse(f"interface:{rota}", args=[certame["edital"].id, certame["marco"]])
    return client.post(url, dados or {}, follow=True).content.decode()


def _campos(corpo, rota, certame):
    acao = reverse(f"interface:{rota}", args=[certame["edital"].id, certame["marco"]])
    formulario = re.search(
        rf'<form method="post" action="{re.escape(acao)}">(.*?)</form>', corpo, re.S
    )
    assert formulario, f"a tela não oferece {rota}"
    return dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', formulario.group(1)))


def _oferece(certame):
    return reverse(
        "interface:declarar-extracao-nao-realizada", args=[certame["edital"].id, certame["marco"]]
    )


def test_do_concurso_pulado_ao_sorteio_com_o_seguinte(certame, client):
    recusado = _postar(client, certame, "observar-ocorrencia-do-sorteio")
    assert "Declarar que a extração 6115 não foi realizada" in recusado
    campos = _campos(recusado, "declarar-extracao-nao-realizada", certame)
    assert campos["referencia"] == "6115"

    declarado = _postar(
        client,
        certame,
        "declarar-extracao-nao-realizada",
        {**campos, "motivo": "Suspensa por comunicado da Caixa.", "ciencia": "1"},
    )
    assert "sem extração publicada" in declarado
    assert "Obter a semente pública: extração 6116 na fonte" in declarado
    assert "Extração não realizada, declarada pela comissão." in declarado
    assert "Suspensa por comunicado" not in declarado

    # O duplo clique responde como da primeira vez, e não descarta a seguinte.
    repetido = _postar(
        client,
        certame,
        "declarar-extracao-nao-realizada",
        {**campos, "motivo": "Suspensa por comunicado da Caixa.", "ciencia": "1"},
    )
    assert "sem extração publicada" in repetido
    assert list(OcorrenciaDaFonte.objects.values_list("referencia", flat=True)) == ["6115"]

    observado = _postar(client, certame, "observar-ocorrencia-do-sorteio")
    assert "003296 071832 034774 050827 036316" in observado
    _postar(client, certame, "realizar-sorteio", _campos(observado, "realizar-sorteio", certame))

    sorteio = Sorteio.objects.get()
    assert sorteio.ocorrencia.referencia == "6116"
    # A verificação pública reproduz a ordem, e o manifesto diz o concurso declarado e o usado.
    verificacao = client.get(reverse("portal:verificar-sorteio", args=[sorteio.id]))
    assert "ordem reproduzida integralmente" in verificacao.content.decode()
    manifesto = client.get(reverse("portal:manifesto-do-sorteio", args=[sorteio.id])).json()
    assert manifesto["method"]["occurrence"] == "6115"
    assert manifesto["seed"]["occurrence"] == "6116"


def test_o_centro_e_a_tela_leem_a_indisponibilidade_declarada(certame, client):
    campos = _campos(
        _postar(client, certame, "observar-ocorrencia-do-sorteio"),
        "declarar-extracao-nao-realizada",
        certame,
    )
    _postar(
        client,
        certame,
        "declarar-extracao-nao-realizada",
        {**campos, "motivo": "Suspensa.", "ciencia": "1"},
    )
    centro = client.get(reverse("interface:detalhe", args=[certame["edital"].id]))
    assert centro.status_code == 200
    # A semente continua por obter, e a oferta da declaração não reaparece sozinha.
    tela = client.get(
        reverse("interface:sorteio", args=[certame["edital"].id, certame["marco"]])
    ).content.decode()
    assert "A extração <strong>6116</strong>" in tela
    assert _oferece(certame) not in tela


def test_antes_de_a_caixa_passar_adiante_a_tela_nao_oferece(certame, client):
    certame["servidor"].respostas["federal"] = "ultimo"
    corpo = _postar(client, certame, "observar-ocorrencia-do-sorteio")
    assert "a Caixa respondeu que esse concurso não existe" in corpo
    assert _oferece(certame) not in corpo


def test_a_ciencia_de_uma_extracao_nao_vale_para_outra(certame, client):
    corpo = _postar(
        client,
        certame,
        "declarar-extracao-nao-realizada",
        {"referencia": "6116", "motivo": "Suspensa.", "ciencia": "1"},
    )
    assert "Não foi possível registrar a declaração" in corpo
    assert not OcorrenciaDaFonte.objects.exists()


def test_sem_a_ciencia_o_formulario_volta_com_o_motivo(certame, client):
    corpo = _postar(
        client,
        certame,
        "declarar-extracao-nao-realizada",
        {"referencia": "6115", "motivo": "Suspensa por comunicado."},
    )
    assert "Marque a ciência" in corpo
    assert ">Suspensa por comunicado.</textarea>" in corpo
    assert not OcorrenciaDaFonte.objects.exists()


def test_quem_so_le_nao_declara(certame, client):
    identificar(client, "auditor", ["auditor"])
    resposta = client.post(_oferece(certame), {"referencia": "6115"})
    assert resposta.status_code in (403, 404)
    assert not OcorrenciaDaFonte.objects.exists()
