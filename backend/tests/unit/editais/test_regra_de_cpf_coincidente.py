from copy import deepcopy

import pytest

from processo_seletivo.editais.domain.validation import (
    RESTRICAO_VIOLADA,
    blocking_findings,
    validate_for_publication,
)
from tests.fixtures.snapshot import rascunho_completo

EVIDENCIA = "00000000-0000-0000-0000-000000018001"
REVISAO = "00000000-0000-0000-0000-000000018002"
VANTAGEM = "00000000-0000-0000-0000-000000018003"


def _conteudo():
    conteudo = deepcopy(rascunho_completo())
    conteudo["schedule"][0].update(
        id="00000000-0000-0000-0000-000000000701",
        startAt="2026-11-01T08:00:00-03:00",
        endAt="2026-11-10T18:00:00-03:00",
        isRegistrationPeriod=True,
    )
    conteudo["schedule"].extend(
        [
            {
                "id": EVIDENCIA,
                "type": "EVIDENCIA_DE_IDENTIFICACAO",
                "description": "Apresentação de evidência",
                "startAt": "2026-11-11T08:00:00-03:00",
                "endAt": "2026-11-12T18:00:00-03:00",
                "order": 90,
                "status": "PLANEJADO",
                "location": "",
                "isRegistrationPeriod": False,
                "shownInPdf": True,
            },
            {
                "id": REVISAO,
                "type": "REVISAO_DE_IDENTIDADE",
                "description": "Revisão da decisão",
                "startAt": "2026-11-13T08:00:00-03:00",
                "endAt": "2026-11-14T18:00:00-03:00",
                "order": 91,
                "status": "PLANEJADO",
                "location": "",
                "isRegistrationPeriod": False,
                "shownInPdf": True,
            },
            {
                "id": VANTAGEM,
                "type": "RESULTADO",
                "description": "Primeiro ato de vantagem",
                "startAt": "2026-11-20T08:00:00-03:00",
                "endAt": "2026-11-20T18:00:00-03:00",
                "order": 92,
                "status": "PLANEJADO",
                "location": "",
                "isRegistrationPeriod": False,
                "shownInPdf": True,
            },
        ]
    )
    for etapa in conteudo["stages"]:
        etapa["scheduleEventId"] = VANTAGEM
    conteudo["coincidentCpfRule"] = {
        "evidenceEventId": EVIDENCIA,
        "reviewEventId": REVISAO,
        "institutionalEmail": "selecao@ifes.edu.br",
        "instructions": "Apresente documento oficial com foto.",
        "retentionDays": 365,
        "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_EDITAL_LIMIT",
    }
    return conteudo


def _achados_da_regra(conteudo):
    return [
        achado
        for achado in blocking_findings(validate_for_publication(conteudo))
        if achado.path.startswith("/coincidentCpfRule")
    ]


def test_regra_com_janelas_ordenadas_e_referencias_do_edital_passa():
    assert _achados_da_regra(_conteudo()) == []


def test_publicacao_da_regra_nao_exige_comissao_ou_presidencia():
    """A validação normativa depende do Edital; comissão é contingência operacional posterior."""
    achados = blocking_findings(validate_for_publication(_conteudo()))

    assert not any("comiss" in achado.message.lower() for achado in achados)


def test_evento_de_outro_edital_e_recusado():
    conteudo = _conteudo()
    conteudo["coincidentCpfRule"]["evidenceEventId"] = "00000000-0000-0000-0000-000000018099"

    achados = _achados_da_regra(conteudo)

    assert [achado.code for achado in achados] == [RESTRICAO_VIOLADA]


@pytest.mark.parametrize("campo", ["institutionalEmail", "instructions"])
def test_texto_obrigatorio_nao_pode_ser_vazio(campo):
    conteudo = _conteudo()
    conteudo["coincidentCpfRule"][campo] = ""

    assert len(_achados_da_regra(conteudo)) == 1


def test_revisao_precisa_comecar_depois_da_evidencia():
    conteudo = _conteudo()
    revisao = next(evento for evento in conteudo["schedule"] if evento["id"] == REVISAO)
    revisao["startAt"] = "2026-11-12T17:00:00-03:00"

    achados = _achados_da_regra(conteudo)

    assert any("depois" in achado.message for achado in achados)


def test_evidencia_precisa_terminar_depois_das_inscricoes():
    conteudo = _conteudo()
    evidencia = next(evento for evento in conteudo["schedule"] if evento["id"] == EVIDENCIA)
    evidencia["endAt"] = "2026-11-10T17:00:00-03:00"

    achados = _achados_da_regra(conteudo)

    assert any("depois das inscrições" in achado.message for achado in achados)


@pytest.mark.parametrize(
    ("evento_id", "campo"),
    [(EVIDENCIA, "evidenceEventId"), (REVISAO, "reviewEventId")],
)
@pytest.mark.parametrize("termino", [None, ""])
def test_janela_sem_termino_e_recusada(evento_id, campo, termino):
    """FR-8405: o prazo é período. O Edital 101/2026 da homologação publicou a revisão num Evento
    pontual — o `endAt` nulo escapava pelo `TypeError` — e o caso decidido nunca ficou definitivo.
    """
    conteudo = _conteudo()
    evento = next(item for item in conteudo["schedule"] if item["id"] == evento_id)
    evento["endAt"] = termino

    achados = _achados_da_regra(conteudo)

    assert [(achado.code, achado.path) for achado in achados] == [
        (RESTRICAO_VIOLADA, f"/coincidentCpfRule/{campo}")
    ]
    assert "início e término" in achados[0].message


def test_as_duas_janelas_pontuais_sao_recusadas_as_duas():
    """O caso da homologação: evidência e revisão em Eventos pontuais, um achado para cada."""
    conteudo = _conteudo()
    for evento in conteudo["schedule"]:
        if evento["id"] in {EVIDENCIA, REVISAO}:
            evento["endAt"] = None

    achados = _achados_da_regra(conteudo)

    assert sorted(achado.path for achado in achados) == [
        "/coincidentCpfRule/evidenceEventId",
        "/coincidentCpfRule/reviewEventId",
    ]
