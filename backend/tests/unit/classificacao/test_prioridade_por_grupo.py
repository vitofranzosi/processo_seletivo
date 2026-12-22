"""O grupo antes da nota, na partição que produz a ordem (204, FR-10812, FR-10813, FR-10816)."""

from decimal import Decimal

from processo_seletivo.classificacao.domain.desempate import ordenar, ordenar_com_trajetoria
from processo_seletivo.classificacao.domain.universo import comparar, recorte_da_regra

ETAPA = "00000000-0000-0000-0000-0000000000e1"
ORDEM = {"g1": 1, "g2": 2, "g3": 3}
POR_ENTREVISTA = {
    "id": "c1",
    "order": 1,
    "type": "MAIOR_PONTUACAO_NA_ETAPA",
    "parameters": {"stageId": ETAPA},
    "whenMissing": "ULTIMO_NO_CRITERIO",
}


def pessoa(nome, pontuacao, grupo, na_etapa=None):
    return {
        "nome": nome,
        "pontuacao": Decimal(pontuacao),
        "grupo_id": grupo,
        "pontuacoes": {} if na_etapa is None else {ETAPA: Decimal(na_etapa)},
        "fatos": {},
    }


def posicoes(ordem):
    return [(item["nome"], item["posicao"]) for item in ordem]


def test_o_grupo_vem_antes_da_nota():
    gente = [pessoa("externo", 98, "g3"), pessoa("campus", 61, "g1"), pessoa("campi", 90, "g2")]

    ordem = ordenar(gente, [], precedencia=ORDEM)

    assert posicoes(ordem) == [("campus", 1), ("campi", 2), ("externo", 3)]


def test_dentro_do_grupo_valem_a_nota_e_o_desempate():
    gente = [
        pessoa("a", 80, "g1", na_etapa=5),
        pessoa("b", 80, "g1", na_etapa=9),
        pessoa("c", 95, "g1", na_etapa=1),
        pessoa("d", 99, "g2", na_etapa=10),
    ]

    ordem = ordenar(gente, [POR_ENTREVISTA], precedencia=ORDEM)

    assert posicoes(ordem) == [("c", 1), ("b", 2), ("a", 3), ("d", 4)]
    assert ordem[1]["separado_por"] == POR_ENTREVISTA


def test_a_mesma_nota_em_grupos_diferentes_nao_e_empate():
    ordem = ordenar([pessoa("a", 80, "g1"), pessoa("b", 80, "g2")], [], precedencia=ORDEM)

    assert posicoes(ordem) == [("a", 1), ("b", 2)]
    assert not any(item["empate_residual"] for item in ordem)


def test_o_empate_residual_consome_posicoes_so_no_grupo_dele():
    gente = [
        pessoa("a", 80, "g1"),
        pessoa("b", 80, "g1"),
        pessoa("c", 70, "g1"),
        pessoa("d", 80, "g2"),
    ]

    ordem = ordenar(gente, [], precedencia=ORDEM)

    assert sorted(posicoes(ordem)) == [("a", 1), ("b", 1), ("c", 3), ("d", 4)]
    assert {item["nome"] for item in ordem if item["empate_residual"]} == {"a", "b"}


def test_o_caminho_da_previa_so_traz_gente_do_proprio_grupo():
    gente = [pessoa("a", 80, "g1"), pessoa("b", 80, "g2"), pessoa("c", 80, "g2")]

    ordem = ordenar_com_trajetoria(gente, [], precedencia=ORDEM)

    juntos = {item["nome"]: [m["nome"] for m in item["grupo_da_pontuacao"]] for item in ordem}
    assert juntos == {"a": ["a"], "b": ["b", "c"], "c": ["b", "c"]}


def test_quem_nao_tem_grupo_conhecido_vem_por_ultimo():
    gente = [pessoa("sem", 99, None), pessoa("a", 10, "g3"), pessoa("alheio", 98, "outro")]

    ordem = ordenar(gente, [], precedencia=ORDEM)

    assert posicoes(ordem) == [("a", 1), ("sem", 2), ("alheio", 3)]


def test_sem_prioridade_a_ordem_e_a_de_antes():
    """O marco que não observa os grupos os ignora, mesmo que a pessoa tenha um (FR-10816)."""
    gente = [pessoa("a", 80, "g1"), pessoa("b", 98, "g3"), pessoa("c", 80, "g2")]
    sem_grupo = [{k: v for k, v in item.items() if k != "grupo_id"} for item in gente]

    ordem = ordenar(gente, [])

    assert posicoes(ordem) == posicoes(ordenar(sem_grupo, [])) == [("b", 1), ("a", 2), ("c", 2)]


# --- a obsolescência ----------------------------------------------------------------------------


def _conteudo(**do_marco):
    marco = {"id": "m1", "stages": [ETAPA], **do_marco}
    return {
        "profiles": [{"id": "p1", "classificationMilestones": [marco]}],
        "stages": [{"id": ETAPA, "weight": "1"}],
        "priorityGroups": [
            {"id": "g2", "position": 2, "name": "Grupo 2"},
            {"id": "g1", "position": 1, "name": "Grupo 1"},
        ],
    }


def _regra(conteudo):
    return recorte_da_regra(conteudo, perfil_id="p1", marco_id="m1")


def test_a_chave_falsa_do_degrau_31_nao_muda_a_regra_do_ato_de_antes():
    antes = _conteudo()
    del antes["priorityGroups"]

    assert _regra(antes) == _regra(_conteudo(groupPriority=False))


def test_a_ordem_dos_grupos_e_regra_do_marco_que_os_observa():
    trocados = _conteudo(groupPriority=True)
    for grupo in trocados["priorityGroups"]:
        grupo["position"] = 3 - grupo["position"]
    renomeado = _conteudo(groupPriority=True)
    renomeado["priorityGroups"][0]["name"] = "Outros campi"

    assert _regra(_conteudo(groupPriority=True)) != _regra(trocados)
    assert _regra(_conteudo(groupPriority=True)) == _regra(renomeado)


def _comparar(gravado, atual):
    regra = _regra(_conteudo())
    return comparar(gravado=gravado, atual=atual, regra_gravada=regra, regra_atual=regra)


def test_o_ato_que_nao_gravou_grupos_nao_diverge_por_eles():
    assert _comparar({}, {}) == []
    assert _comparar({}, {"participantGroups": {"i1": "g1"}}) == []


def test_o_grupo_comprovado_depois_da_ordem_e_causa_nomeada():
    [diferenca] = _comparar(
        {"participants": ["i1", "i2"], "participantGroups": {"i1": "g1", "i2": "g1"}},
        {"participants": ["i1", "i2"], "participantGroups": {"i1": "g1", "i2": "g2"}},
    )

    assert diferenca["tipo"] == "grupos_alterados"
    assert diferenca["mudaram"] == ["i2"]
