import pytest
from django.urls import reverse

from processo_seletivo.coincidencias.application.evidencias import enviar
from processo_seletivo.coincidencias.models import EvidenciaDeIdentificacao
from tests.fixtures.candidato import pdf
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.authorization]


def _urls(cenario):
    caso = cenario.caso
    return (
        reverse("interface:coincidencias-fila", args=[caso.edital.processo_id, caso.edital_id]),
        reverse(
            "interface:coincidencias-detalhe",
            args=[caso.edital.processo_id, caso.edital_id, caso.id],
        ),
    )


def test_publicador_sem_capacidade_nao_abre_fila_nem_detalhe(
    client, settings, caso_de_cpf_da_maria
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "publicador", ["publicador"])

    for url in _urls(caso_de_cpf_da_maria):
        assert client.get(url).status_code == 404


def test_escopo_alheio_recebe_a_mesma_recusa(client, settings, caso_de_cpf_da_maria):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "gestor-alheio", ["gestor"], escopo="outra-unidade")

    for url in _urls(caso_de_cpf_da_maria):
        assert client.get(url).status_code == 404


def test_publicador_nao_abre_arquivo_mesmo_conhecendo_todos_os_ids(
    client, settings, caso_de_cpf_da_maria
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    cenario = caso_de_cpf_da_maria
    evidencia = enviar(
        solicitacao=cenario.solicitacao,
        identity_subject=cenario.inscricao.identity_subject,
        tipo=EvidenciaDeIdentificacao.Tipo.DOCUMENTO_COM_FOTO,
        arquivo=pdf("identificacao.pdf"),
    )
    identificar(client, "publicador", ["publicador"])
    url = reverse(
        "interface:coincidencias-arquivo",
        args=[
            cenario.caso.edital.processo_id,
            cenario.caso.edital_id,
            cenario.caso.id,
            "evidencia",
            evidencia.id,
        ],
    )

    assert client.get(url).status_code == 404


def test_gestor_baixa_evidencia_privada_para_conferencia(client, settings, caso_de_cpf_da_maria):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    cenario = caso_de_cpf_da_maria
    evidencia = enviar(
        solicitacao=cenario.solicitacao,
        identity_subject=cenario.inscricao.identity_subject,
        tipo=EvidenciaDeIdentificacao.Tipo.DOCUMENTO_COM_FOTO,
        arquivo=pdf("identificacao.pdf"),
    )
    identificar(client, "bruno.gestor", ["gestor"])
    url = reverse(
        "interface:coincidencias-arquivo",
        args=[
            cenario.caso.edital.processo_id,
            cenario.caso.edital_id,
            cenario.caso.id,
            "evidencia",
            evidencia.id,
        ],
    )

    resposta = client.get(f"{url}?baixar=1")

    assert resposta.status_code == 200
    assert resposta["Content-Disposition"].startswith("attachment;")
    assert resposta["Cache-Control"].startswith("no-store")
    assert resposta["Content-Security-Policy"] == "sandbox"
    assert b"%PDF" in b"".join(resposta.streaming_content)
