"""A composição sem a regra de CPF coincidente (193, FR-9501 a FR-9503).

Até a `193`, quem elaborava declarava a regra na etapa Inscrição: dois Eventos, e-mail,
orientações e guarda. Desde ela, todo Edital segue o tratamento, e a etapa não pergunta nada. A
finalidade de identificação dos documentos fica (FR-9506): é ela que diz se o documento já
entregue na inscrição instrui o caso.
"""

import pytest
from django.urls import reverse

from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from tests.fixtures.edital import actor_headers, identificador
from tests.fixtures.selecao import rascunho_de_selecao
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def edital_para_regra(api_client, manager_headers, process_payload):
    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    edital = Edital.objects.get(processo_id=criado.json()["id"])
    api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        rascunho_de_selecao(),
        format="json",
        **{
            **actor_headers("preparador", ["edital:elaborar"], key="regra-cpf-tela-1"),
            "HTTP_IF_MATCH": '"1"',
        },
    )
    edital.refresh_from_db()
    return edital


def _url(edital):
    return reverse("interface:compor-etapa", args=[edital.id, "inscricao"])


def _campos(**ajustes):
    campos = {
        "periodo-inscricoes": identificador(402, 0),
        "teto-inscricoes": "2",
        "requerimento-momento": "",
        "requerimento-declaracao": "",
    }
    campos.update(ajustes)
    return campos


def test_a_etapa_nao_pergunta_nada_sobre_cpf_coincidente(client, seletor_ligado, edital_para_regra):
    """FR-9501: nem seção, nem Evento de evidência ou revisão, nem e-mail, orientação ou guarda."""
    identificar(client, "ana.elaboradora", ["elaborador"])

    corpo = client.get(_url(edital_para_regra)).content.decode()

    assert "inscricao-cpf-coincidente" not in corpo
    assert "CPF coincidente" not in corpo
    for campo in (
        "cpf-coincidente-ativo",
        "cpf-evento-evidencia",
        "cpf-evento-revisao",
        "cpf-email-institucional",
        "cpf-instrucoes",
        "cpf-retencao-dias",
    ):
        assert campo not in corpo, campo


def test_os_campos_antigos_enviados_a_mao_nao_declaram_regra(
    client, seletor_ligado, edital_para_regra
):
    """O POST que ainda traga os campos da `182` grava a etapa e deixa a regra nula (FR-9503)."""
    identificar(client, "ana.elaboradora", ["elaborador"])
    dados = _campos(
        **{
            "cpf-coincidente-ativo": "on",
            "cpf-evento-evidencia": identificador(402, 0),
            "cpf-email-institucional": "selecao@ifes.edu.br",
            "cpf-instrucoes": "Envie documento oficial.",
            "cpf-retencao-dias": "90",
        }
    )

    resposta = client.post(_url(edital_para_regra), dados)

    edital_para_regra.refresh_from_db()
    assert resposta.status_code == 302, resposta.content
    assert edital_snapshot(edital_para_regra)["coincidentCpfRule"] is None


def test_documento_pode_ser_classificado_para_reaproveitamento(
    client, seletor_ligado, edital_para_regra
):
    identificar(client, "ana.elaboradora", ["elaborador"])
    dados = _campos(
        **{
            "documento-0-id": identificador(412, 0),
            "documento-0-key": "identificacao",
            "documento-0-name": "Documento oficial com CPF",
            "documento-0-instructions": "Frente e verso.",
            "documento-0-required": "on",
            "documento-0-order": "1",
            "documento-0-profileId": "",
            "documento-0-modalityId": "",
            "documento-0-moment": "AT_ENROLLMENT",
            "documento-0-identityEvidenceKind": "PHOTO_ID_WITH_CPF",
        }
    )

    resposta = client.post(_url(edital_para_regra), dados)

    edital_para_regra.refresh_from_db()
    documento = edital_para_regra.documentos_exigidos.get(key="identificacao")
    corpo = client.get(_url(edital_para_regra)).content.decode()
    assert resposta.status_code == 302, resposta.content
    assert documento.finalidade_de_identificacao == "PHOTO_ID_WITH_CPF"
    assert 'value="PHOTO_ID_WITH_CPF" selected' in corpo
