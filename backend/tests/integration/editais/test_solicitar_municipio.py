"""O comando que grava se o Edital pergunta o município do candidato (205, FR-10903, FR-10904)."""

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application.residencia import (
    OPERACAO,
    atualizar_municipio_do_candidato,
)
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.edital import actor_headers
from tests.fixtures.selecao import rascunho_de_selecao

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def edital(api_client, manager_headers, process_payload):
    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    return Edital.objects.get(processo_id=criado.json()["id"])


def _gravar(edital, solicita, *, ator=None, revisao=None):
    return atualizar_municipio_do_candidato(
        actor=ator or ator_institucional("ana.elaboradora", "edital:elaborar"),
        edital_id=edital.id,
        expected_revision=edital.revision if revisao is None else revisao,
        solicita=solicita,
    )


def _recusa(edital, solicita=True, **kwargs):
    with pytest.raises(DomainError) as recusa:
        _gravar(edital, solicita, **kwargs)
    edital.refresh_from_db()
    return recusa.value


def _registros():
    return RegistroAuditoria.objects.filter(operation=OPERACAO)


def test_o_edital_nasce_sem_perguntar(edital):
    assert edital.solicita_municipio is False


def test_ligar_e_desligar_fica_na_trilha(edital):
    ligado = _gravar(edital, True)
    assert ligado.solicita_municipio is True
    assert ligado.revision == edital.revision + 1

    assert _gravar(ligado, False).solicita_municipio is False
    assert [registro.reason for registro in _registros().order_by("occurred_at")] == [
        "solicita município e estado",
        "não solicita município e estado",
    ]


def test_o_mesmo_valor_nao_grava_nem_audita(edital):
    igual = _gravar(edital, False)

    assert igual.revision == edital.revision
    assert not _registros().exists()


def test_sem_a_permissao_de_elaborar_e_recusado(edital):
    recusa = _recusa(edital, ator=ator_institucional("caio", "edital:homologar"))

    assert recusa.status == 403
    assert edital.solicita_municipio is False


def test_edital_de_outro_escopo_nao_e_encontrado(edital):
    de_fora = ator_institucional("ana", "edital:elaborar", escopo="outro-campus")

    assert _recusa(edital, ator=de_fora).status == 404


def test_a_revisao_obsoleta_e_recusada(edital):
    recusa = _recusa(edital, revisao=edital.revision + 7)

    assert (recusa.code, recusa.status) == ("stale_revision", 412)


@pytest.mark.parametrize("valor", ["sim", None, 1])
def test_so_sim_ou_nao(edital, valor):
    assert _recusa(edital, valor).status == 422


def test_depois_de_publicado_nao_muda(selecao):
    recusa = _recusa(selecao)

    assert (recusa.code, recusa.status) == ("invalid_state", 409)
    assert selecao.solicita_municipio is False


def test_substituir_o_rascunho_nao_apaga_a_escolha(api_client, edital):
    """FR-10904: `replace_draft` apaga o que não for reenviado, e esta coluna não passa por ele."""
    edital = _gravar(edital, True)

    gravado = api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        rascunho_de_selecao(),
        format="json",
        **{
            **actor_headers("preparador", ["edital:elaborar"], key="municipio-0001"),
            "HTTP_IF_MATCH": f'"{edital.revision}"',
        },
    )

    edital.refresh_from_db()
    assert gravado.status_code < 400, gravado.content
    assert edital.solicita_municipio is True
