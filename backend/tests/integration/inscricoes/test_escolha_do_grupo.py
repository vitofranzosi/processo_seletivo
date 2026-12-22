"""A pessoa escolhe um grupo, e ele congela no envio (204, T030; FR-10807, FR-10808, FR-10810)."""

import pytest

from processo_seletivo.inscricoes.application.rascunho import gravar_dados
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao, reconhecer_versao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.models import VersaoConsolidada
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.candidato import MARIA, MODALIDADE_AC, MODALIDADE_PPP, registrar
from tests.fixtures.grupos import GRUPO_1, GRUPO_2, GRUPO_3, publicar_selecao_com_grupos
from tests.fixtures.publicacao import create_retification, publish_retification
from tests.fixtures.residencia import abrir, com_documentos

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def edital(raiz_de_arquivos, api_client, manager_headers, process_payload):
    return publicar_selecao_com_grupos(api_client, manager_headers, process_payload)


@pytest.fixture
def pronta(edital):
    """Tudo o que o envio pede, menos o grupo."""
    registrar(MARIA)
    return com_documentos(abrir(edital))


def _escolher(inscricao, grupo, **dados):
    return gravar_dados(
        identidade=MARIA,
        inscricao=inscricao,
        dados={"modality_id": inscricao.modality_id, "grupo_id": grupo, **dados},
    )


def _enviar(inscricao):
    return enviar_inscricao(
        identidade=MARIA,
        inscricao=inscricao,
        declaracoes={"veracidade": True, "ciencia": True},
        idempotency_key="204-envio",
    )


def _recusa(funcao, *args):
    with pytest.raises(DomainError) as recusa:
        funcao(*args)
    return recusa.value


def test_o_envio_sem_grupo_e_recusado_e_diz_o_que_falta(pronta):
    recusa = _recusa(_enviar, pronta)

    assert (recusa.code, recusa.status) == ("group_required", 422)
    assert "em qual grupo você concorre" in recusa.detail
    assert Inscricao.objects.get(pk=pronta.pk).status == Inscricao.Status.RASCUNHO


def test_o_grupo_escolhido_vai_com_o_envio(pronta):
    enviada = _enviar(_escolher(pronta, GRUPO_2))

    assert str(enviada.grupo_id) == GRUPO_2
    assert str(enviada.modality_id) == MODALIDADE_AC, "o grupo não responde pela modalidade"


def test_grupo_e_modalidade_mudam_um_sem_o_outro(edital):
    """FR-10810: dois campos, duas escolhas."""
    registrar(MARIA)
    inscricao = _escolher(abrir(edital), GRUPO_1, modality_id=MODALIDADE_PPP)
    inscricao = _escolher(inscricao, GRUPO_3)
    assert (str(inscricao.modality_id), str(inscricao.grupo_id)) == (MODALIDADE_PPP, GRUPO_3)

    inscricao = gravar_dados(
        identidade=MARIA, inscricao=inscricao, dados={"modality_id": MODALIDADE_AC}
    )
    assert str(inscricao.grupo_id) == GRUPO_3, "o que não veio não se apaga"


def test_o_rascunho_se_guarda_sem_grupo(pronta):
    assert _escolher(pronta, "").grupo_id is None


@pytest.mark.parametrize("grupo", ["00000000-0000-4000-8000-000000009999", "nao-e-uuid"])
def test_o_grupo_que_o_edital_nao_tem_e_recusado(pronta, grupo):
    assert _recusa(_escolher, pronta, grupo).code == "group_not_available"


def test_o_grupo_retirado_pela_retificacao_se_escolhe_de_novo(api_client, edital, pronta):
    """O rascunho não trava a Retificação, e o envio confere contra a versão que passou a valer."""
    escolhida = _escolher(pronta, GRUPO_3)
    publish_retification(
        api_client,
        create_retification(
            api_client,
            edital,
            [{"targetPath": f"/priorityGroups/id={GRUPO_3}", "operation": "REMOVE"}],
        ),
    )
    vigente = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    reconhecer_versao(identidade=MARIA, inscricao=escolhida, versao=vigente)
    escolhida.refresh_from_db()

    assert _recusa(_enviar, escolhida).code == "group_not_available"
    assert str(_enviar(_escolher(escolhida, GRUPO_2)).grupo_id) == GRUPO_2


def test_o_edital_sem_grupos_ignora_o_que_chegar(selecao, candidatos_registrados):
    """FR-10823: o `POST` montado à mão não grava grupo num Edital que não os tem."""
    inscricao = com_documentos(abrir(selecao))
    inscricao = _escolher(inscricao, GRUPO_1)

    assert inscricao.grupo_id is None
    assert _enviar(inscricao).grupo_id is None
