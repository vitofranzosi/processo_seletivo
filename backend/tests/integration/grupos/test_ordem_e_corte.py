"""A ordem e o corte com grupos de prioridade, sobre o banco (204, T017; US1, US4)."""

import pytest

from processo_seletivo.classificacao.application.corte import calcular_corte, geracao_vigente
from processo_seletivo.classificacao.application.reproducao import divergencias_da_reproducao
from processo_seletivo.classificacao.application.selectors import estado_do_marco
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.grupos import GRUPO_1, GRUPO_2, GRUPO_3, MARCO_1, cortar, montar, ordenar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

# O melhor da prova é externo; o Grupo 1 tem as notas mais baixas.
PROVA = ("62.0000", "70.0000", "80.0000", "95.0000", "90.0000")
GRUPO_DE_CADA_UM = {0: GRUPO_1, 1: GRUPO_1, 2: GRUPO_2, 3: GRUPO_3, 4: GRUPO_3, 5: GRUPO_1}


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload):
    return montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        pontuacoes=PROVA,
        grupos=GRUPO_DE_CADA_UM,
        alvo=4,
    )


def _indices(cenario, ids):
    onde = {str(item.id): n for n, item in enumerate(cenario["inscricoes"])}
    return [onde[str(item)] for item in ids]


def test_a_ordem_segue_os_grupos_e_o_ato_diz_o_de_cada_um(cenario):
    ato = ordenar(cenario)

    linhas = list(ato.posicoes.filter(posicao__isnull=False).order_by("posicao"))
    assert _indices(cenario, [linha.inscricao_id for linha in linhas]) == [1, 0, 2, 3, 4]
    assert [str(linha.grupo_id) for linha in linhas] == [
        GRUPO_1,
        GRUPO_1,
        GRUPO_2,
        GRUPO_3,
        GRUPO_3,
    ]
    assert ato.universo["participantGroups"] == {
        str(item.id): GRUPO_DE_CADA_UM[n] for n, item in enumerate(cenario["inscricoes"])
    }


def test_a_ordem_nasce_em_dia_e_se_reproduz(cenario):
    ato = ordenar(cenario)

    estado = estado_do_marco(edital=cenario["edital"], marco_id=MARCO_1)
    assert estado["obsoleto"] is False
    assert [linha["grupo"] for linha in estado["proposta"]["posicoes"]][:3] == [
        "Grupo 1 — Campus",
        "Grupo 1 — Campus",
        "Grupo 2 — Outros campi",
    ]
    assert divergencias_da_reproducao(ato) == []


def test_o_corte_diz_quem_entrou_pela_prioridade_e_quem_completou(cenario):
    ordenar(cenario)
    cortar(cenario)

    [corte] = geracao_vigente(edital=cenario["edital"], perfil_id=PROFILE_ID, marco_id=MARCO_1)
    itens = list(corte.itens.filter(consequencia="PROGREDIU").order_by("posicao"))
    assert _indices(cenario, [item.inscricao_id for item in itens]) == [1, 0, 2, 3]
    assert [item.motivo for item in itens] == [
        "Grupo 1 — Campus: pela prioridade",
        "Grupo 1 — Campus: pela prioridade",
        "Grupo 2 — Outros campi: para completar",
        "Grupo 3 — Externos: para completar",
    ]
    fora = corte.itens.exclude(consequencia="PROGREDIU").order_by("posicao").first()
    assert "além da última alcançada" in fora.motivo


def test_a_lista_reservada_ordena_pelo_grupo_dentro_dela(
    gestor, api_client, manager_headers, process_payload
):
    from tests.fixtures.grupos import MODALIDADE_PPI, proposta

    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        pontuacoes=PROVA,
        grupos=GRUPO_DE_CADA_UM,
        modalidades={0: MODALIDADE_PPI, 3: MODALIDADE_PPI},
    )

    reservada = proposta(cenario, lista=MODALIDADE_PPI)["posicoes"]

    assert _indices(cenario, [linha["inscricao_id"] for linha in reservada]) == [0, 3]


def test_sem_prioridade_o_corte_nao_ganha_motivo(
    gestor, api_client, manager_headers, process_payload
):
    """SC-4601: o cenário da `014` de sempre, com quem entrou sem frase nenhuma."""
    from tests.fixtures.corte import MARCO, montar_cenario_do_corte

    edital, _, _ = montar_cenario_do_corte(gestor, api_client, manager_headers, process_payload)

    corte = calcular_corte(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)
    assert [item["motivo"] for item in corte["itens"] if item["consequencia"] == "PROGREDIU"] == [
        "",
        "",
    ]
    assert "participantGroups" not in corte["ato"].universo
