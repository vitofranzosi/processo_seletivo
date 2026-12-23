"""O grupo vale até a vaga (204, T037; Q-GP-3, FR-10819, história 3)."""

import pytest

from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.divulgacao.domain.conteudo import compor, partes_por_grupo
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.grupos import (
    GRUPO_1,
    GRUPO_2,
    GRUPO_3,
    GRUPOS,
    MARCO_2,
    ate_a_vaga,
    convocar,
    montar,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

ORDEM = "A ordem dos grupos é Grupo 1 — Campus, Grupo 2 — Outros campi e Grupo 3 — Externos"


def _montar(gestor, api_client, manager_headers, process_payload, notas, grupos, **opcoes):
    return montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        pontuacoes=notas,
        grupos=grupos,
        alvo=4,
        ppi=None,
        **opcoes,
    )


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload):
    """Uma vaga; o do Grupo 1 tem a pior soma, e os do Grupo 3, a melhor."""
    montado = _montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        ["62.0000", "95.0000", "99.0000"],
        {0: GRUPO_1, 1: GRUPO_2, 2: GRUPO_3, 3: GRUPO_1},
    )
    return ate_a_vaga(montado, {0: "62.0000", 1: "95.0000", 2: "99.0000"})


def _fundamento(cenario, indice):
    return Convocacao.objects.get(inscricao=cenario["inscricoes"][indice]).fundamento


def test_a_vaga_e_do_grupo_1_e_a_convocacao_diz_por_que(cenario):
    convocar(cenario, cenario["inscricoes"][0])

    assert _fundamento(cenario, 0) == (
        "Convocação no Edital, na ordem de classificação vigente. "
        f"Grupo de prioridade: Grupo 1 — Campus. {ORDEM}."
    )


def test_o_grupo_2_nao_passa_a_frente_com_nota_maior(cenario):
    with pytest.raises(DomainError):
        convocar(cenario, cenario["inscricoes"][1])
    assert not Convocacao.objects.exists()


def test_o_resultado_final_lista_o_grupo_1_antes(cenario):
    from processo_seletivo.classificacao.application.selectors import ato_vigente

    ato = ato_vigente(edital=cenario["edital"], marco_id=MARCO_2, lista_id=None)
    partes = partes_por_grupo(compor(ato)["posicoes"])

    assert [parte["grupo"] for parte in partes] == [grupo["name"] for grupo in GRUPOS]
    assert [item["posicao"] for parte in partes for item in parte["posicoes"]] == [1, 2, 3]


def test_sem_ninguem_do_grupo_1_a_vaga_vai_ao_primeiro_do_2(
    gestor, api_client, manager_headers, process_payload
):
    cenario = ate_a_vaga(
        _montar(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            ["70.0000", "80.0000", "99.0000"],
            {0: GRUPO_2, 1: GRUPO_2, 2: GRUPO_3, 3: GRUPO_3},
        ),
        {0: "70.0000", 1: "80.0000", 2: "99.0000"},
    )
    convocar(cenario, cenario["inscricoes"][1])

    assert _fundamento(cenario, 1).endswith(
        f"{ORDEM}, e ninguém do “Grupo 1 — Campus” aguarda chamada nesta lista."
    )


def test_o_gesto_dos_titulares_grava_o_grupo_que_a_previa_mostrou(
    gestor, api_client, manager_headers, process_payload
):
    """Duas vagas, um grupo para cada: o segundo é chamado com o primeiro já fora da fila."""
    cenario = ate_a_vaga(
        _montar(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            ["62.0000", "95.0000", "99.0000"],
            {0: GRUPO_1, 1: GRUPO_2, 2: GRUPO_3, 3: GRUPO_1},
            geral=2,
        ),
        {0: "62.0000", 1: "95.0000", 2: "99.0000"},
    )
    edital = cenario["edital"]
    previa = fluxo.previa_dos_titulares(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO_2, lista_id=None
    )
    fluxo.convocar_titulares(
        actor=cenario["gestor"],
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO_2,
        alcance_confirmado=previa["assinatura"],
        complemento="Item 9.1 do Edital",
        idempotency_key="204-titulares",
    )

    razoes = [pessoa["razao_do_grupo"] for pessoa in previa["pessoas"]]
    assert "aguarda chamada" not in razoes[0]
    assert razoes[1].endswith("ninguém do “Grupo 1 — Campus” aguarda chamada nesta lista.")
    for indice, razao in enumerate(razoes):
        texto = _fundamento(cenario, indice)
        assert texto == f"{previa['fundamento']} Complemento: Item 9.1 do Edital. {razao}"
