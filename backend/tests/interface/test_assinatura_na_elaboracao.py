"""A exigência da assinatura vem do modelo, e a elaboração não a perde (242)."""

import pytest

from processo_seletivo.editais.domain import documentos as dominio
from processo_seletivo.editais.domain.documentos import ASSINATURA_DO_RESPONSAVEL
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from tests.fixtures import responsavel as r
from tests.fixtures.edital import identificador
from tests.interface.conftest import identificar
from tests.interface.test_compor_sem_regra_de_cpf import _campos, _url, edital_para_regra

__all__ = ["edital_para_regra"]

pytestmark = pytest.mark.django_db(transaction=True)


def gravar(client, edital, **extra):
    return client.post(
        _url(edital),
        _campos(
            **{
                "documento-0-id": identificador(2421, 0),
                "documento-0-key": "assinatura",
                "documento-0-name": r.NOME,
                "documento-0-instructions": "",
                "documento-0-required": "on",
                "documento-0-order": "1",
                "documento-0-profileId": "",
                "documento-0-modalityId": "",
                "documento-0-moment": "AT_CALL",
                "documento-0-requiredWhen": r.CONDICAO,
                "documento-0-identityEvidenceKind": ASSINATURA_DO_RESPONSAVEL,
                **extra,
            }
        ),
    )


def test_gravar_a_etapa_nao_apaga_a_exigencia_nem_pergunta_por_ela(
    client, seletor_ligado, edital_para_regra
):
    """FR-14457, SC-7807."""
    identificar(client, "ana.elaboradora", ["elaborador"])
    assert gravar(client, edital_para_regra).status_code == 302
    corpo = client.get(_url(edital_para_regra)).content.decode()

    assert 'type="hidden" name="documento-0-identityEvidenceKind"' in corpo
    assert '<select id="documento-0-identityEvidenceKind"' not in corpo
    assert "Para dispensar a assinatura, remova o documento." in corpo
    # Nos demais documentos, a escolha continua sem oferecer a finalidade.
    assert '<option value="GUARDIAN_SIGNED_REQUEST"' not in corpo
    edital_para_regra.refresh_from_db()
    publicado = edital_snapshot(edital_para_regra)["documentRequirements"][0]
    assert publicado["identityEvidenceKind"] == ASSINATURA_DO_RESPONSAVEL


def problemas(*requisitos, pede=True):
    return [m for _, _, m in dominio.problemas_da_assinatura(requisitos, pede_requerimento=pede)]


def test_a_publicacao_recusa_o_que_o_gps_nao_teria_como_cobrar():
    """FR-14458."""
    certo = r.documento_da_assinatura()
    assert problemas(certo) == []
    assert "não pede o Requerimento de Matrícula" in problemas(certo, pede=False)[0]
    for torto in (
        {"required": False, "requiredWhen": None},
        {"moment": "AT_ENROLLMENT", "requiredWhen": None},
        {"requiredWhen": None},
    ):
        assert len(problemas(r.documento_da_assinatura(**torto))) == 1
    assert "repete" in problemas(certo, {**certo, "id": "outro"})[0]


def test_o_nome_e_o_texto_nao_fazem_a_exigencia():
    """FR-14456: só a finalidade. Um Edital publicado antes, com um documento parecido, não muda."""
    parecido = r.documento_da_assinatura(identityEvidenceKind=None)
    assert not dominio.exige_a_assinatura({"documentRequirements": [parecido]})
    assert dominio.exige_a_assinatura({"documentRequirements": [r.documento_da_assinatura()]})


def test_a_conferencia_da_publicacao_traz_o_impeditivo():
    from processo_seletivo.editais.domain.validation import _assinatura_do_responsavel

    achado = _assinatura_do_responsavel(
        {"documentRequirements": [r.documento_da_assinatura()], "matriculationRequest": None}
    )
    assert [a.code for a in achado] == ["guardian_signature_incoherent"]
