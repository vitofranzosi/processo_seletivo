"""O comando que grava os grupos de prioridade do Edital (204, T011; FR-10800 a FR-10802)."""

import uuid

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application.grupos import OPERACAO, atualizar_grupos
from processo_seletivo.editais.models import GrupoDePrioridade
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.grupos import GRUPO_1, GRUPO_2, GRUPOS

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def edital(api_client, manager_headers, process_payload):
    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    return Edital.objects.get(processo_id=criado.json()["id"])


def _gravar(edital, grupos, *, ator=None, revisao=None):
    return atualizar_grupos(
        actor=ator or ator_institucional("ana.elaboradora", "edital:elaborar"),
        edital_id=edital.id,
        expected_revision=edital.revision if revisao is None else revisao,
        grupos=grupos,
    )


def _recusa(edital, grupos=GRUPOS, **kwargs):
    with pytest.raises(DomainError) as recusa:
        _gravar(edital, grupos, **kwargs)
    assert not GrupoDePrioridade.objects.filter(edital=edital).exists()
    return recusa.value


def _registros():
    return RegistroAuditoria.objects.filter(operation=OPERACAO).order_by("occurred_at")


def test_grava_na_ordem_recebida_e_registra(edital):
    gravado = _gravar(edital, GRUPOS)

    assert gravado.revision == edital.revision + 1
    assert [str(g.pk) for g in gravado.grupos_de_prioridade.all()] == [g["id"] for g in GRUPOS]
    assert [g.posicao for g in gravado.grupos_de_prioridade.all()] == [1, 2, 3]
    assert "; ".join(g["name"] for g in GRUPOS) in _registros().get().reason


def test_reordenar_preserva_a_identidade(edital):
    gravado = _gravar(_gravar(edital, GRUPOS), GRUPOS[::-1])

    assert [str(g.pk) for g in gravado.grupos_de_prioridade.all()] == [
        g["id"] for g in GRUPOS[::-1]
    ]
    assert [g.posicao for g in gravado.grupos_de_prioridade.all()] == [1, 2, 3]


def test_a_mesma_lista_nao_grava_nem_audita(edital):
    gravado = _gravar(edital, GRUPOS)

    assert _gravar(gravado, GRUPOS).revision == gravado.revision
    assert _registros().count() == 1


def test_a_lista_vazia_retira_os_grupos(edital):
    assert not _gravar(_gravar(edital, GRUPOS), []).grupos_de_prioridade.exists()
    assert _registros().last().reason == "sem grupos de prioridade"


@pytest.mark.parametrize(
    ("mudanca", "campo"),
    [
        ({"name": "  "}, "grupo-2-nome"),
        ({"name": "x" * 121}, "grupo-2-nome"),
        ({"name": "GRUPO 1 —  Câmpus".replace("â", "a")}, "grupo-2-nome"),
        ({"definition": ""}, "grupo-2-definicao"),
        ({"id": "nao-e-uuid"}, "grupos"),
        ({"id": GRUPO_1}, "grupos"),
    ],
    ids=["sem-nome", "nome-longo", "nome-repetido", "sem-definicao", "id-invalido", "id-repetido"],
)
def test_a_recusa_nomeia_o_campo(edital, mudanca, campo):
    recusa = _recusa(edital, [GRUPOS[0], {**GRUPOS[1], **mudanca}])

    assert (recusa.code, recusa.status, recusa.campo) == ("grupos_invalidos", 422, campo)


def test_um_grupo_so_e_recusado(edital):
    assert "Com um grupo só" in _recusa(edital, GRUPOS[:1]).detail


def test_o_grupo_de_outro_edital_nao_e_tomado(edital, api_client, manager_headers, process_payload):
    """A identidade vem do formulário: aceitá-la de fora apagaria o grupo do outro Edital."""
    outro = {
        **process_payload,
        "institutionalCode": "PS-2026-204",
        "firstEdital": {**process_payload["firstEdital"], "number": "204"},
    }
    criado = api_client.post(
        "/api/v1/admin/processos",
        outro,
        format="json",
        **{**manager_headers, "HTTP_IDEMPOTENCY_KEY": "outro-processo-204"},
    )
    _gravar(Edital.objects.get(processo_id=criado.json()["id"]), GRUPOS)

    recusa = _recusa(edital, [{**GRUPOS[0], "id": str(uuid.uuid4())}, GRUPOS[1]])
    assert "outro Edital" in recusa.detail
    assert GrupoDePrioridade.objects.filter(pk=GRUPO_2).exists()


def test_sem_permissao_fora_do_escopo_e_revisao_obsoleta(edital):
    assert _recusa(edital, ator=ator_institucional("caio", "edital:homologar")).status == 403
    de_fora = ator_institucional("ana", "edital:elaborar", escopo="outro-campus")
    assert _recusa(edital, ator=de_fora).status == 404
    assert _recusa(edital, revisao=edital.revision + 7).code == "stale_revision"


def test_so_em_elaboracao(edital):
    Edital.objects.filter(pk=edital.pk).update(status=Edital.Status.EM_REVISAO)
    assert _recusa(edital).code == "invalid_state"
