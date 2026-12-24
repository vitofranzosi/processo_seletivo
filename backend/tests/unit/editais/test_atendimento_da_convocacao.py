"""O que a conferência do Edital impede sobre lugar e atendimento (217, FR-12010 a FR-12017)."""

import pytest

from processo_seletivo.editais.domain import validation as v
from processo_seletivo.editais.domain.validation import Severity, validate_for_publication
from tests.fixtures.snapshot import EVENTO, PERFIL, conteudo_normativo

CODIGOS = {
    "profile_cuts_without_call_attendance",
    "call_venue_missing",
    "call_venue_unknown",
    "call_venue_address_missing",
    "call_attendance_unknown",
    "call_via_gps_without_request",
    "call_nothing_with_request",
    "call_event_missing",
    "call_in_person_without_place",
}


def documento(nome="Histórico escolar", **campos):
    return {
        "id": "00000000-0000-0000-0000-000000000901",
        "key": "historico",
        "name": nome,
        "instructions": "",
        "required": True,
        "order": 1,
        "moment": "AT_CALL",
        "profileId": None,
        "modalityId": None,
        "modalityCode": None,
        "requiredWhen": None,
        "reusesRequirementId": None,
        "attachmentId": None,
        "identityEvidenceKind": None,
        **campos,
    }


def edital(forma="STATED_IN_CALL", *, evento=None, documentos=(), requerimento=None, **raiz):
    """O conteúdo publicável, com a mesma resposta nos três Perfis, que cortam."""
    conteudo = conteudo_normativo()
    for perfil in conteudo["profiles"]:
        perfil["callAttendance"], perfil["callAttendanceEventId"] = forma, evento
    conteudo["documentRequirements"] = list(documentos)
    if requerimento:
        conteudo["matriculationRequest"] = {"moment": requerimento, "declarationText": "Declaro."}
    return {**conteudo, **raiz}


def achados(conteudo, ato=v.ATO_DE_PUBLICACAO):
    return [a for a in validate_for_publication(conteudo, ato=ato) if a.code in CODIGOS]


def codigos(conteudo, **ato):
    return {a.code for a in achados(conteudo, **ato)}


def test_o_edital_que_responde_nao_tem_achado():
    assert codigos(edital()) == set()


def test_sem_resposta_nao_publica_e_continua_retificavel():
    """FR-12010, FR-12011, FR-12015: a falta é da publicação, e nunca da Retificação."""
    calado = edital(None, callVenue=None)
    encontrados = achados(calado)
    assert {a.code for a in encontrados} == {
        "profile_cuts_without_call_attendance",
        "call_venue_missing",
    }
    assert all(a.severity == Severity.BLOCKING_ERROR for a in encontrados)
    do_perfil = [a for a in encontrados if a.code == "profile_cuts_without_call_attendance"]
    assert len(do_perfil) == 3 and "P1" in do_perfil[0].message
    assert codigos(calado, ato=v.ATO_DE_RETIFICACAO) == set()


def test_o_lugar_so_se_pergunta_a_quem_publica():
    """FR-12006."""
    conteudo = edital(callVenue=None)
    for perfil in conteudo["profiles"]:
        perfil["callForm"] = "INDIVIDUAL_MESSAGE"
    assert codigos(conteudo) == set()


@pytest.mark.parametrize("ato", [v.ATO_DE_PUBLICACAO, v.ATO_DE_RETIFICACAO])
def test_outro_endereco_sem_dizer_qual(ato):
    assert codigos(edital(callVenue="OTHER", callVenueAddress=" "), ato=ato) == {
        "call_venue_address_missing"
    }
    assert codigos(edital(callVenue="OTHER", callVenueAddress="https://x.br"), ato=ato) == set()
    assert codigos(edital(callVenue="MURAL"), ato=ato) == {"call_venue_unknown"}


@pytest.mark.parametrize("ato", [v.ATO_DE_PUBLICACAO, v.ATO_DE_RETIFICACAO])
def test_pelo_gps_e_preciso_haver_o_que_enviar(ato):
    """FR-12012, FR-12015."""
    vazio = achados(edital("VIA_GPS"), ato=ato)
    assert {a.code for a in vazio} == {"call_via_gps_without_request"} and len(vazio) == 3
    for cheio in (
        edital("VIA_GPS", documentos=[documento()]),
        edital("VIA_GPS", documentos=[documento(requiredWhen="no caso de cotista")]),
        edital("VIA_GPS", requerimento="AT_CALL"),
    ):
        assert codigos(cheio, ato=ato) == set()
    da_inscricao = edital("VIA_GPS", documentos=[documento(moment="AT_ENROLLMENT")])
    assert codigos(da_inscricao, ato=ato) == {"call_via_gps_without_request"}


@pytest.mark.parametrize(
    "pedido",
    [
        {"documentos": [documento()]},
        {"documentos": [documento(required=False)]},
        {"documentos": [documento(requiredWhen="no caso de cotista")]},
        {"requerimento": "AT_CALL"},
    ],
    ids=["obrigatório", "facultativo", "condicional", "requerimento"],
)
def test_nada_a_fazer_nao_convive_com_pedido_nenhum(pedido):
    """FR-12013, FR-12016: a recusa nomeia o que foi pedido."""
    encontrados = achados(edital("NOTHING", **pedido), ato=v.ATO_DE_RETIFICACAO)
    assert {a.code for a in encontrados} == {"call_nothing_with_request"}
    nome = "Requerimento de Matrícula" if "requerimento" in pedido else "Histórico escolar"
    assert nome in encontrados[0].message
    assert codigos(edital("NOTHING", requerimento="AT_ENROLLMENT")) == set()


def test_o_documento_de_um_perfil_so_contradiz_o_dele():
    contradicao = achados(edital("NOTHING", documentos=[documento(profileId=PERFIL["B"])]))
    assert [a.path for a in contradicao] == [f"/profiles/id={PERFIL['B']}/callAttendance"]


def test_o_evento_apontado_precisa_estar_no_cronograma():
    """FR-12014."""
    ausente = edital("IN_PERSON", evento="00000000-0000-0000-0000-0000000009ff")
    assert codigos(ausente) == {"call_event_missing"}
    cancelado = edital("IN_PERSON", evento=EVENTO["B"])
    cancelado["schedule"][1].update(status="CANCELADO", location="Campus")
    assert codigos(cancelado, ato=v.ATO_DE_RETIFICACAO) == {"call_event_missing"}
    # Mudada a resposta, o apontamento que ficou não diz nada.
    assert codigos(edital("NOTHING", evento="00000000-0000-0000-0000-0000000009ff")) == set()


def test_pessoalmente_sem_local_avisa_e_publica():
    sem_evento = achados(edital("IN_PERSON"))
    assert {a.severity for a in sem_evento} == {Severity.WARNING}
    assert {a.code for a in sem_evento} == {"call_in_person_without_place"}
    com_local = edital("IN_PERSON", evento=EVENTO["B"])
    com_local["schedule"][1]["location"] = "Campus Serra"
    assert codigos(com_local) == set()
    assert codigos(edital("OTHER_CHANNEL")) == set()


def test_o_perfil_que_nao_corta_nao_responde():
    """Edge Cases: ele não convoca ninguém."""
    conteudo = edital(None)
    for perfil in conteudo["profiles"]:
        for marco in perfil["classificationMilestones"]:
            marco["cutRule"] = None
    assert codigos({**conteudo, "callVenue": None}) == set()


def test_a_forma_desconhecida_e_recusada():
    assert codigos(edital("PELO_CORREIO"), ato=v.ATO_DE_RETIFICACAO) == {"call_attendance_unknown"}
