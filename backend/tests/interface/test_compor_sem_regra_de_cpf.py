"""A regra da `182` nasce pelo canal de quem elabora, antes da publicação."""

import pytest
from django.urls import reverse

from processo_seletivo.coincidencias.models import RegraDeCpfCoincidente
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from tests.fixtures.edital import actor_headers, identificador
from tests.fixtures.selecao import rascunho_de_selecao
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

EVIDENCIA = identificador(410, 0)
REVISAO = identificador(411, 0)


PONTUAL = identificador(412, 0)


@pytest.fixture
def edital_para_regra(api_client, manager_headers, process_payload):
    return _edital(api_client, manager_headers, process_payload)


def _edital(api_client, manager_headers, process_payload, *, extras=()):
    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    edital = Edital.objects.get(processo_id=criado.json()["id"])
    rascunho = rascunho_de_selecao()
    rascunho["schedule"].extend(
        [
            {
                "id": EVIDENCIA,
                "type": "CPF_EVIDENCIA",
                "description": "Apresentação de evidência",
                "startAt": "2026-09-30T09:00:00-03:00",
                "endAt": "2026-10-02T18:00:00-03:00",
                "order": 2,
            },
            {
                "id": REVISAO,
                "type": "CPF_REVISAO",
                "description": "Manifestação e revisão",
                "startAt": "2026-10-03T09:00:00-03:00",
                "endAt": "2026-10-05T18:00:00-03:00",
                "order": 3,
            },
            *extras,
        ]
    )
    api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        rascunho,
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
        "cpf-coincidente-ativo": "on",
        "cpf-evento-evidencia": EVIDENCIA,
        "cpf-evento-revisao": REVISAO,
        "cpf-email-institucional": "selecao@ifes.edu.br",
        "cpf-instrucoes": "Envie documento oficial e informe o protocolo.",
        "cpf-retencao-dias": "90",
    }
    campos.update(ajustes)
    return campos


def test_a_etapa_oferece_regra_e_finalidade_do_documento(client, seletor_ligado, edital_para_regra):
    identificar(client, "ana.elaboradora", ["elaborador"])

    corpo = client.get(_url(edital_para_regra)).content.decode()

    assert 'id="inscricao-cpf-coincidente"' in corpo
    assert 'id="cpf-evento-evidencia"' in corpo
    assert 'id="cpf-evento-revisao"' in corpo
    assert 'id="cpf-email-institucional"' in corpo
    assert 'id="cpf-instrucoes"' in corpo
    assert 'id="cpf-retencao-dias"' in corpo
    assert "Uso na conferência de identidade" not in corpo, "não há documento nesta fixture"


def test_os_prazos_da_regra_so_oferecem_eventos_com_termino(
    client, seletor_ligado, api_client, manager_headers, process_payload
):
    """FR-8405: o prazo é período. O Evento pontual não é oferecido — foi a escolha que travou o
    Edital 101/2026 da homologação —, e continua oferecido ao período das inscrições, que é outro
    seletor e outra regra."""
    edital = _edital(
        api_client,
        manager_headers,
        process_payload,
        extras=[
            {
                "id": PONTUAL,
                "type": "Análise",
                "description": "Análise da prova de títulos",
                "startAt": "2026-10-06T09:00:00-03:00",
                "endAt": None,
                "order": 4,
            }
        ],
    )
    identificar(client, "ana.elaboradora", ["elaborador"])

    corpo = client.get(_url(edital)).content.decode()

    def opcoes(seletor):
        inicio = corpo.index(f'<select id="{seletor}"')
        return corpo[inicio : corpo.index("</select>", inicio)]

    for seletor in ("cpf-evento-evidencia", "cpf-evento-revisao"):
        assert PONTUAL not in opcoes(seletor), seletor
        assert REVISAO in opcoes(seletor), seletor
    assert PONTUAL in opcoes("periodo-inscricoes")
    assert 'id="ajuda-cpf-periodos"' in corpo


def test_a_regra_composta_pela_tela_fica_no_snapshot(client, seletor_ligado, edital_para_regra):
    identificar(client, "ana.elaboradora", ["elaborador"])

    resposta = client.post(_url(edital_para_regra), _campos())

    edital_para_regra.refresh_from_db()
    regra = RegraDeCpfCoincidente.objects.get(edital=edital_para_regra)
    publicada = edital_snapshot(edital_para_regra)["coincidentCpfRule"]
    assert resposta.status_code == 302, resposta.content
    assert str(regra.evento_de_evidencia_id) == EVIDENCIA
    assert str(regra.evento_de_revisao_id) == REVISAO
    assert publicada == {
        "evidenceEventId": EVIDENCIA,
        "reviewEventId": REVISAO,
        "institutionalEmail": "selecao@ifes.edu.br",
        "instructions": "Envie documento oficial e informe o protocolo.",
        "retentionDays": 90,
        "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_EDITAL_LIMIT",
    }


def test_evento_de_outro_edital_e_recusado(client, seletor_ligado, edital_para_regra):
    identificar(client, "ana.elaboradora", ["elaborador"])

    resposta = client.post(
        _url(edital_para_regra),
        _campos(**{"cpf-evento-evidencia": identificador(999, 0)}),
    )

    assert resposta.status_code == 200
    assert "Escolha um Evento do Cronograma deste Edital" in resposta.content.decode()
    assert not RegraDeCpfCoincidente.objects.filter(edital=edital_para_regra).exists()


def test_desmarcar_retira_a_regra_antes_da_publicacao(client, seletor_ligado, edital_para_regra):
    identificar(client, "ana.elaboradora", ["elaborador"])
    client.post(_url(edital_para_regra), _campos())
    edital_para_regra.refresh_from_db()

    dados = _campos()
    dados.pop("cpf-coincidente-ativo")
    resposta = client.post(_url(edital_para_regra), dados)

    assert resposta.status_code == 302
    assert not RegraDeCpfCoincidente.objects.filter(edital=edital_para_regra).exists()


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
