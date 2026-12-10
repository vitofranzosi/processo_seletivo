import pytest
from django.test import Client
from django.urls import reverse

from processo_seletivo.coincidencias.models import EvidenciaDeIdentificacao
from tests.fixtures.candidato import MARIA, identificar, pdf

pytestmark = pytest.mark.django_db


def test_post_da_gestao_sem_csrf_e_recusado(caso_de_cpf_da_maria):
    cliente = Client(enforce_csrf_checks=True)
    caso = caso_de_cpf_da_maria.caso
    resposta = cliente.post(
        reverse(
            "interface:coincidencias-detalhe",
            args=[caso.edital.processo_id, caso.edital_id, caso.id],
        ),
        {"acao": "manifestacao"},
    )
    assert resposta.status_code == 403


def test_arquivo_privado_nao_tem_url_publica(caso_de_cpf_da_maria):
    arquivo = caso_de_cpf_da_maria.solicitacao.evidencias.model._meta.get_field("arquivo")
    try:
        arquivo.storage.url("sentinela.pdf")
    except ValueError as erro:
        assert "não tem endereço público" in str(erro)
    else:
        raise AssertionError("o armazenamento privado devolveu URL pública")


def test_pdf_privado_usa_no_store_nosniff_e_sandbox(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)
    client.post(
        reverse("portal:identificacao", args=[caso_de_cpf_da_maria.inscricao.id]),
        {
            "tipo": EvidenciaDeIdentificacao.Tipo.DOCUMENTO_COM_FOTO,
            "arquivo": pdf("ativo.pdf", b"/JavaScript /OpenAction"),
        },
    )
    evidencia = EvidenciaDeIdentificacao.objects.get()

    resposta = client.get(
        reverse(
            "portal:evidencia-de-identificacao",
            args=[caso_de_cpf_da_maria.inscricao.id, evidencia.id],
        )
    )

    assert resposta["Cache-Control"].startswith("no-store")
    assert resposta["X-Content-Type-Options"] == "nosniff"
    assert resposta["Content-Security-Policy"] == "sandbox"
    assert b"JavaScript" in b"".join(resposta.streaming_content)
