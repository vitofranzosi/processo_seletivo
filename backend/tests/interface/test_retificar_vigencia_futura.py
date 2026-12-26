"""Compor sobre uma Retificação publicada que ainda não vigora (225, FR-12731).

A base é a última versão publicada, mesmo futura, e isso não muda. O que muda é quando se sabe que a
vigência imediata será recusada: ao abrir a tela, e não depois de submeter e homologar.
"""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.publicacoes.models_retificacao import Retificacao, VersaoConsolidada
from tests.fixtures.publicacao import (
    create_retification,
    publish_original,
    retify,
    try_publish_retification,
)
from tests.interface.conftest import identificar
from tests.interface.test_retificar import campos

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

AVISO = "só passa a valer"
ANTES_DA_OUTRA = "passaria a valer antes de outra, já publicada"


def _titulo(valor):
    return [{"targetPath": "/title", "operation": "REPLACE", "newValue": valor}]


@pytest.fixture
def edital(api_client, manager_headers, process_payload):
    return publish_original(api_client, manager_headers, process_payload)


@pytest.fixture
def vigencia_da_outra():
    return timezone.localtime(timezone.now() + timedelta(days=15)).replace(second=0, microsecond=0)


@pytest.fixture
def futura(api_client, edital, vigencia_da_outra):
    """Uma Retificação publicada do título, que só vigora daqui a quinze dias."""
    retify(
        api_client,
        edital,
        _titulo("Título futuro"),
        effective_at=vigencia_da_outra.isoformat(),
        suffix="futura",
    )
    return VersaoConsolidada.objects.filter(edital=edital).latest("valid_from")


def _tela(client, edital, dados=None):
    endereco = reverse("interface:retificar", args=[edital.id])
    resposta = client.get(endereco) if dados is None else client.post(endereco, dados)
    return resposta, resposta.content.decode()


def test_a_tela_avisa_antes_de_compor(client, seletor_ligado, edital, futura, vigencia_da_outra):
    identificar(client, "ana.elaboradora", ["elaborador"])

    _, corpo = _tela(client, edital)
    assert AVISO in corpo
    assert vigencia_da_outra.strftime("%d/%m/%Y") in corpo
    assert "imediata será recusada" in " ".join(corpo.split())

    # E a conferência não chama de "vigente hoje" o que ainda não vigora.
    _, corpo = _tela(client, edital, campos(futura, **{"/title": "Outro título"}))
    assert "O que vai mudar (1)" in corpo
    assert "Vigente hoje" not in corpo
    assert '<th scope="col">Na versão-base</th>' in corpo


def test_sem_vigencia_futura_a_tela_nao_avisa(client, seletor_ligado, edital):
    identificar(client, "ana.elaboradora", ["elaborador"])
    _, corpo = _tela(client, edital)
    assert AVISO not in corpo
    assert "que vigora desde" in " ".join(corpo.split())


def test_vigencia_declarada_antes_da_futura_e_recusada_ao_criar(
    client, seletor_ligado, edital, futura, vigencia_da_outra
):
    identificar(client, "ana.elaboradora", ["elaborador"])
    amanha = timezone.localtime(timezone.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    dados = {
        **campos(futura, **{"/title": "Outro título"}),
        "justificativa": "Correção",
    }
    # Já na conferência, pela mesma regra (123, FR-3940).
    _, corpo = _tela(client, edital, {**dados, "vigencia": amanha})
    assert ANTES_DA_OUTRA in corpo

    dados["confirmar"] = "1"
    resposta, corpo = _tela(client, edital, {**dados, "vigencia": amanha})
    assert resposta.status_code == 200
    assert ANTES_DA_OUTRA in corpo
    # A que veio da fixture é a única que existe: a recusada não ficou gravada.
    assert Retificacao.objects.count() == 1

    # A partir da data da outra, a mesma mudança é legítima.
    a_partir_dela = vigencia_da_outra.strftime("%Y-%m-%dT%H:%M")
    resposta, _ = _tela(client, edital, {**dados, "vigencia": a_partir_dela})
    assert resposta.status_code == 302


def test_a_publicacao_imediata_continua_recusada_e_agora_diz_por_que(api_client, edital, futura):
    """Sem vigência declarada, criar não recusa: publicada depois daquela data, ela valeria."""
    imediata = create_retification(
        api_client, edital, _titulo("Outro título"), suffix="imediata", base=futura
    )
    resposta = try_publish_retification(api_client, imediata, suffix="imediata")
    assert resposta.status_code == 409
    assert resposta.json()["code"] == "expected_hash_mismatch"
    assert ANTES_DA_OUTRA in resposta.json()["detail"]


def test_o_campo_que_a_futura_nao_muda_continua_a_aceitar_vigencia_imediata(
    api_client, edital, futura
):
    nome = futura.content["profiles"][0]
    imediata = create_retification(
        api_client,
        edital,
        [
            {
                "targetPath": f"/profiles/id={nome['id']}/name",
                "operation": "REPLACE",
                "newValue": "Perfil renomeado",
            }
        ],
        suffix="outro-campo",
        base=futura,
    )
    resposta = try_publish_retification(api_client, imediata, suffix="outro-campo")
    assert resposta.status_code == 201, resposta.content
