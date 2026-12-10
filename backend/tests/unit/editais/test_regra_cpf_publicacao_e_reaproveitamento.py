from processo_seletivo.editais.domain.reaproveitamento import mapa_de_identidades, remapear
from processo_seletivo.publicacoes.infrastructure.pdf import regra_de_cpf_coincidente

EVIDENCIA = "00000000-0000-4000-8000-000000018001"
REVISAO = "00000000-0000-4000-8000-000000018002"


def _conteudo():
    return {
        "schedule": [
            {
                "id": EVIDENCIA,
                "startAt": "2026-11-25T08:00:00-03:00",
                "endAt": "2026-11-26T18:00:00-03:00",
            },
            {
                "id": REVISAO,
                "startAt": "2026-11-27T08:00:00-03:00",
                "endAt": "2026-11-28T18:00:00-03:00",
            },
        ],
        "profiles": [],
        "stages": [],
        "documentRequirements": [],
        "attachments": [],
        "maxInscricoesPorCandidato": 2,
        "coincidentCpfRule": {
            "evidenceEventId": EVIDENCIA,
            "reviewEventId": REVISAO,
            "institutionalEmail": "selecao@ifes.edu.br",
            "instructions": "Envie documento oficial com foto.",
            "retentionDays": 365,
            "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_EDITAL_LIMIT",
        },
    }


def test_reaproveitamento_remapeia_as_duas_janelas_da_regra():
    conteudo = _conteudo()
    mapa = mapa_de_identidades(conteudo)

    copiado = remapear(conteudo, mapa)

    assert copiado["coincidentCpfRule"]["evidenceEventId"] == mapa[EVIDENCIA]
    assert copiado["coincidentCpfRule"]["reviewEventId"] == mapa[REVISAO]
    assert copiado["coincidentCpfRule"]["institutionalEmail"] == "selecao@ifes.edu.br"


def test_pdf_diz_janelas_canal_regra_de_ordem_e_limite():
    texto = " ".join(regra_de_cpf_coincidente(_conteudo()))

    assert "todas permanecem recebidas" in texto
    assert "mais recentemente em cada Perfil" in texto
    assert "limite total de 2" in texto
    assert "selecao@ifes.edu.br" in texto
    assert "documento oficial com foto" in texto


def test_edital_sem_regra_nao_ganha_texto_novo():
    assert regra_de_cpf_coincidente({}) == []
