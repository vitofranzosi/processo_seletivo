"""O que a publicação cobra dos grupos de prioridade, achado por achado (204, T018; T-008)."""

import copy

import pytest

from processo_seletivo.editais.application.grupos import grupos_declarados
from processo_seletivo.editais.domain.validation import (
    ATO_DE_RETIFICACAO,
    Severity,
    validate_for_publication,
)
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.publicacoes.models import VersaoConsolidada
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.grupos import (
    GRUPO_2,
    MARCO_1,
    MARCO_2,
    publicar_com_grupos,
    rascunho_com_prioridade,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def conteudo(api_client, manager_headers, process_payload):
    edital = publicar_com_grupos(
        api_client, manager_headers, process_payload, draft=rascunho_com_prioridade()[0]
    )
    publicado = VersaoConsolidada.objects.get(edital=edital).content
    assert elevar(edital_snapshot(edital))["priorityGroups"] == publicado["priorityGroups"]
    return copy.deepcopy(publicado)


def _achados(conteudo):
    return [
        (item.code, item.severity, item.path)
        for item in validate_for_publication(conteudo)
        if "group" in item.code
    ]


def _marco(conteudo, identidade):
    marcos = conteudo["profiles"][0]["classificationMilestones"]
    return next(m for m in marcos if m["id"] == identidade)


def _prova(conteudo):
    return next(e for e in conteudo["stages"] if e["provesPriorityGroup"])


def _do_marco(identidade):
    return f"/profiles/id={PROFILE_ID}/classificationMilestones/id={identidade}/groupPriority"


def test_o_edital_da_fixture_nao_tem_achado(conteudo):
    assert _achados(conteudo) == []


def test_o_marco_terminal_sem_prioridade_e_recusado(conteudo):
    """FR-10831: sem ela, a vaga sairia pela nota só."""
    _marco(conteudo, MARCO_2)["groupPriority"] = False
    assert _achados(conteudo) == [
        ("terminal_milestone_without_group_priority", Severity.BLOCKING_ERROR, _do_marco(MARCO_2))
    ]


def test_o_marco_que_governa_etapa_escolhe(conteudo):
    """FR-10811: a prioridade do marco intermediário é opção do Edital, e a publicação adverte."""
    _marco(conteudo, MARCO_1)["groupPriority"] = False
    assert _achados(conteudo) == [
        ("intermediate_milestone_without_group_priority", Severity.WARNING, _do_marco(MARCO_1))
    ]


def _advertencia(conteudo):
    (achado,) = [a for a in validate_for_publication(conteudo) if "group" in a.code]
    return achado.message


def test_a_advertencia_nomeia_o_marco_a_etapa_e_a_saida(conteudo):
    _marco(conteudo, MARCO_1)["groupPriority"] = False
    mensagem = _advertencia(conteudo)
    assert "decide quem vai à Etapa «Entrevista»" in mensagem
    assert "a vaga" not in mensagem, "a vaga é do marco 2"
    assert "marque a prioridade por grupo" in mensagem


def test_o_marco_da_vaga_que_governa_etapa_tambem_adverte_da_vaga(conteudo):
    """A Etapa que nenhum marco lê (a habilitação, a matrícula) não tira a vaga do marco."""
    perfil = conteudo["profiles"][0]
    perfil["classificationMilestones"] = [_marco(conteudo, MARCO_1)]
    _marco(conteudo, MARCO_1)["groupPriority"] = False
    assert "e quem é chamado para a vaga" in _advertencia(conteudo)


def test_sob_sorteio_a_advertencia_nao_manda_marcar_o_que_a_publicacao_recusa(conteudo):
    marco = _marco(conteudo, MARCO_1)
    marco["groupPriority"] = False
    marco["orderProduction"] = "POR_SORTEIO"
    mensagem = _advertencia(conteudo)
    assert "marque a prioridade" not in mensagem
    assert "sorteio" in mensagem


def test_a_advertencia_do_marco_so_fala_na_publicacao(conteudo):
    """Como a da Etapa da comprovação: repeti-la a cada correção de prazo seria ruído."""
    _marco(conteudo, MARCO_1)["groupPriority"] = False
    achados = validate_for_publication(conteudo, ato=ATO_DE_RETIFICACAO)
    assert not [a for a in achados if "group" in a.code]


def test_prioridade_sem_grupos_e_recusada_em_cada_marco_e_na_etapa(conteudo):
    conteudo["priorityGroups"] = []
    codigos = [codigo for codigo, _, _ in _achados(conteudo)]
    assert sorted(codigos) == [
        "group_priority_without_groups",
        "group_priority_without_groups",
        "group_proof_stage_without_groups",
    ]


def test_prioridade_sobre_ordem_sorteada_e_recusada(conteudo):
    _marco(conteudo, MARCO_1)["orderProduction"] = "POR_SORTEIO"
    assert ("group_priority_over_draw", Severity.BLOCKING_ERROR, _do_marco(MARCO_1)) in _achados(
        conteudo
    )


def test_duas_etapas_de_comprovacao_sao_recusadas(conteudo):
    for etapa in conteudo["stages"]:
        etapa["provesPriorityGroup"] = True
    ((codigo, gravidade, _),) = _achados(conteudo)
    assert (codigo, gravidade) == ("more_than_one_group_proof_stage", Severity.BLOCKING_ERROR)


def test_sem_etapa_de_comprovacao_so_adverte(conteudo):
    """FR-10830: o Edital pode não comprovar o grupo, e quem publica precisa saber."""
    _prova(conteudo)["provesPriorityGroup"] = False
    ((_, gravidade, caminho),) = _achados(conteudo)
    assert (gravidade, caminho) == (Severity.WARNING, "/stages")


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("name", " "),
        ("name", "GRUPO 1 — campus"),
        ("definition", ""),
        ("position", 1),
        ("name", "G" * 121),
    ],
)
def test_o_grupo_incompleto_ou_repetido_e_recusado(conteudo, campo, valor):
    conteudo["priorityGroups"][1][campo] = valor
    achados = _achados(conteudo)
    assert achados and all(gravidade == Severity.BLOCKING_ERROR for _, gravidade, _ in achados)
    assert any(
        caminho.endswith(f"/{campo}") and GRUPO_2 in caminho or campo == "position"
        for _, _, caminho in achados
    )


def test_o_nome_no_limite_passa_na_publicacao_e_na_copia(conteudo):
    """O mesmo limite nos dois: o nome que a Retificação publica precisa caber na cópia."""
    conteudo["priorityGroups"][1]["name"] = "G" * 120
    assert _achados(conteudo) == []
    assert len(grupos_declarados(conteudo["priorityGroups"])) == 3


def test_um_grupo_so_e_recusado(conteudo):
    conteudo["priorityGroups"] = conteudo["priorityGroups"][:1]
    assert [(g, c) for _, g, c in _achados(conteudo)] == [
        (Severity.BLOCKING_ERROR, "/priorityGroups")
    ]
