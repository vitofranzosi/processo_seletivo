"""A lista primeiro, o grupo depois (204, T039; Q-GP-4, FR-10820, SC-4606).

**A leitura jurídica aguarda a procuradoria** (FR-10829). Estes casos são a leitura aprovada: se a
confirmação vier contrária, são eles que dizem o que muda.
"""

import pytest

from processo_seletivo.classificacao.application.corte import geracao_vigente
from processo_seletivo.convocacao.application import selectors as convocacao
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.ocupacao.application import acrescimo_do_perfil
from processo_seletivo.ocupacao.application.selectors import apuracao_vigente
from processo_seletivo.ocupacao.domain import nomes
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.grupos import (
    GRUPO_1,
    GRUPO_2,
    GRUPO_3,
    MARCO_1,
    MARCO_2,
    MODALIDADE_PPI,
    ate_a_vaga,
    convocar,
    cortar,
    montar,
    ordenar,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

LISTAS = (None, MODALIDADE_PPI)


@pytest.fixture
def abrir(gestor, api_client, manager_headers, process_payload):
    def _abrir(pontuacoes, grupos, modalidades, **opcoes):
        return montar(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            pontuacoes=pontuacoes,
            grupos=grupos,
            modalidades=modalidades,
            **{"alvo": 4, **opcoes},
        )

    return _abrir


def _acrescentar(cenario, quantidade):
    """Vagas que chegam depois da publicação, destinadas pela sequência do Edital."""
    edital = cenario["edital"]
    argumentos = {
        "perfil_id": PROFILE_ID,
        "marco_id": MARCO_2,
        "quantidade": quantidade,
        "chamadas_do_perfil": convocacao.chamadas_do_perfil,
    }
    previa = acrescimo_do_perfil.previa_do_acrescimo_no_perfil(edital=edital, **argumentos)
    acrescimo_do_perfil.acrescentar_vagas_no_perfil(
        actor=cenario["gestor"],
        processo_id=edital.processo_id,
        edital_id=edital.id,
        origem="Bolsas liberadas",
        fundamento="Bolsa disponível no curso",
        leitura_confirmada=previa["assinatura"],
        idempotency_key="204-acrescimo",
        correlation_id="teste-204",
        **argumentos,
    )


def test_a_posicao_ppiq_chama_o_grupo_2_da_reservada_e_diz_as_duas_ordens(abrir):
    """SC-4606: na ampla sobra um do Grupo 1 com 80; na PPIQ, um do Grupo 2 com 90."""
    cenario = abrir(
        ["99.0000", "80.0000", "90.0000"],
        {0: GRUPO_1, 1: GRUPO_1, 2: GRUPO_2, 3: GRUPO_3},
        {2: MODALIDADE_PPI},
        geral=0,
        ppi=0,
        sequencia={"positions": [None, MODALIDADE_PPI], "endRule": "RESTART"},
    )
    ate_a_vaga(cenario, {0: "99.0000", 1: "80.0000", 2: "90.0000"}, listas=LISTAS)
    _acrescentar(cenario, 2)

    convocar(cenario, cenario["inscricoes"][2], MODALIDADE_PPI)

    fundamento = Convocacao.objects.get().fundamento
    assert "A sequência de convocação do Edital destinou a esta lista a posição 2." in fundamento
    assert "Grupo de prioridade: Grupo 2 — Outros campi." in fundamento
    assert "ninguém do “Grupo 1 — Campus” aguarda chamada nesta lista" in fundamento


def test_o_corte_da_reservada_poe_o_grupo_1_antes_da_nota(abrir):
    """História 4, cenário 2: 70 do Grupo 1 antes de 95 do Grupo 3, na mesma lista."""
    cenario = abrir(
        ["95.0000", "70.0000"],
        {0: GRUPO_3, 1: GRUPO_1, 2: GRUPO_2},
        {0: MODALIDADE_PPI, 1: MODALIDADE_PPI},
        alvo=1,
    )
    ordenar(cenario, MARCO_1, MODALIDADE_PPI)
    cortar(cenario, MARCO_1, MODALIDADE_PPI)

    corte = geracao_vigente(
        edital=cenario["edital"],
        perfil_id=PROFILE_ID,
        marco_id=MARCO_1,
        lista_id=MODALIDADE_PPI,
    )[0]
    dentro = [str(item.inscricao_id) for item in corte.itens.filter(consequencia="PROGREDIU")]
    assert dentro == [str(cenario["inscricoes"][1].id)]


def test_quem_concorre_pela_reserva_tambem_esta_na_ampla_pelo_grupo(abrir):
    """A concorrência concomitante não muda: na ampla, o PPI do Grupo 2 fica depois do Grupo 1."""
    cenario = abrir(
        ["99.0000", "61.0000", "70.0000"],
        {0: GRUPO_2, 1: GRUPO_1, 2: GRUPO_3, 3: GRUPO_3},
        {0: MODALIDADE_PPI},
    )
    ato = ordenar(cenario, MARCO_1)

    lida = [
        str(p.inscricao_id) for p in ato.posicoes.filter(posicao__isnull=False).order_by("posicao")
    ]
    assert lida == [str(cenario["inscricoes"][n].id) for n in (1, 0, 2)]


def test_a_vaga_revertida_segue_o_grupo_na_ampla(abrir):
    """História 4, cenário 3: sem PPI, a vaga volta à ampla, e lá o grupo vem antes da nota."""
    cenario = abrir(
        ["62.0000", "63.0000", "99.0000"],
        {0: GRUPO_1, 1: GRUPO_2, 2: GRUPO_3, 3: GRUPO_1},
        {},
        geral=1,
        ppi=1,
        reversao=nomes.REVERSAO_POR_SALDO,
    )
    # A reservada primeiro: é a apuração dela que devolve a vaga.
    ate_a_vaga(
        cenario,
        {0: "62.0000", 1: "63.0000", 2: "99.0000"},
        listas=(MODALIDADE_PPI, None),
    )

    ampla = apuracao_vigente(
        edital=cenario["edital"], perfil_id=PROFILE_ID, marco_id=MARCO_2, lista_id=None
    )
    assert ampla.efetivas == 2
    for indice in (0, 1):
        convocar(cenario, cenario["inscricoes"][indice])
    assert Convocacao.objects.filter(especie="VAGA_INICIAL").count() == 2
