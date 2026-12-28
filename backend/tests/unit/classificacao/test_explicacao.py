"""Por que cada posição, lido do caminho do motor (228, FR-13000 a FR-13008, SC-6600).

**A prova principal não compara com o motor: refaz a razão à mão.** Para populações sorteadas, o
critério dito separa de fato as duas pessoas vizinhas, no sentido que ele declara, e nenhum anterior
as separava. Uma explicação que só repetisse a marca do motor passaria por qualquer comparação com
ele, e continuaria errada no empate resolvido por mais de um critério.
"""

import random
from decimal import Decimal

import pytest

from processo_seletivo.classificacao.domain import explicacao
from processo_seletivo.classificacao.domain.desempate import ordenar, ordenar_com_trajetoria

ETAPA, OUTRA_ETAPA, PORTA = "e1", "e2", "e3"
MESES, NASCIMENTO = "f1", "f2"
MAIOR, MENOR, NA_ETAPA = "MAIOR_VALOR_DE_FATO", "MENOR_VALOR_DE_FATO", "MAIOR_PONTUACAO_NA_ETAPA"


def pessoa(nome, nota="41", *, meses=None, nascimento=None, na_etapa=None, grupo=None):
    fatos = {k: v for k, v in ((MESES, meses), (NASCIMENTO, nascimento)) if v is not None}
    return {
        "inscricao_id": nome,
        "pontuacao": None if nota is None else Decimal(nota),
        "pontuacoes": {} if na_etapa is None else {ETAPA: Decimal(na_etapa)},
        "fatos": fatos,
        "grupo_id": grupo,
    }


def criterio(ordem, tipo, alvo, ausente="ULTIMO_NO_CRITERIO"):
    chave = "stageId" if tipo == NA_ETAPA else "factId"
    return {
        "id": f"c{ordem}",
        "order": ordem,
        "type": tipo,
        "parameters": {chave: alvo},
        "whenMissing": ausente,
    }


CRITERIOS = [criterio(1, MAIOR, MESES), criterio(2, MENOR, NASCIMENTO)]


def razoes(pessoas, criterios=CRITERIOS, precedencia=None):
    linhas = ordenar_com_trajetoria(pessoas, criterios, precedencia=precedencia)
    return {
        item["inscricao_id"]: razao
        for item, razao in zip(linhas, explicacao.razoes(linhas), strict=True)
    }


def test_empates_sucessivos_dizem_o_criterio_do_par_e_nao_o_ultimo_do_grupo():
    """O defeito A1: 46, 36 e 36 meses. A do meio perde da primeira pela experiência; a marca que o
    ato grava é a data de nascimento, que a separou da terceira."""
    pessoas = [
        pessoa("giovana", meses=46, nascimento=1981),
        pessoa("fabio", meses=36, nascimento=1979),
        pessoa("joao", meses=36, nascimento=1984),
    ]
    linhas = ordenar_com_trajetoria(pessoas, CRITERIOS)
    assert linhas[1]["separado_por"]["id"] == "c2", "é o que o ato grava, e não muda"

    lidas = razoes(pessoas)

    assert lidas["giovana"]["especie"] == explicacao.A_FRENTE
    assert lidas["giovana"]["criterio"]["id"] == "c1"
    assert lidas["fabio"]["criterio"]["id"] == "c1"
    assert lidas["fabio"]["frente"]["inscricao_id"] == "giovana"
    assert lidas["joao"]["criterio"]["id"] == "c2"
    assert [c["id"] for c in lidas["joao"]["antes"]] == ["c1"], "a experiência não separou o par"


def test_pela_nota_quando_ninguem_tem_a_mesma():
    lidas = razoes([pessoa("a", "50"), pessoa("b", "49")])

    assert {r["especie"] for r in lidas.values()} == {explicacao.PELA_NOTA}
    assert all(r["mesma_nota"] == 0 for r in lidas.values())


def test_o_empate_que_fica_diz_quem_divide():
    lidas = razoes(
        [pessoa("a", meses=5), pessoa("b", meses=1), pessoa("c", meses=1), pessoa("d", "10")]
    )

    assert lidas["a"]["especie"] == explicacao.A_FRENTE
    assert lidas["b"]["especie"] == explicacao.PELO_CRITERIO
    assert [p["inscricao_id"] for p in lidas["b"]["dividem"]] == ["c"]
    assert lidas["d"]["especie"] == explicacao.PELA_NOTA


def test_todos_empatados_sem_criterio():
    lidas = razoes([pessoa("a"), pessoa("b")], criterios=[])

    assert {r["especie"] for r in lidas.values()} == {explicacao.DIVIDIDA}


def test_o_criterio_que_nao_se_aplica_por_ausencia_nao_e_dito_como_quem_decidiu():
    """EC-4: a ausência de um desliga o critério para o grupo, e o seguinte é que separa."""
    regra = [criterio(1, MAIOR, MESES, "CRITERIO_NAO_SE_APLICA"), CRITERIOS[1]]
    lidas = razoes(
        [pessoa("a", meses=5, nascimento=1990), pessoa("b", nascimento=1980)], criterios=regra
    )

    assert lidas["a"]["criterio"]["id"] == "c2"
    assert [c["id"] for c in lidas["a"]["antes"]] == ["c1"]


def test_o_grupo_de_prioridade_vem_antes_da_nota():
    lidas = razoes(
        [pessoa("a", "10", grupo="g1"), pessoa("b", "90", grupo="g2")],
        precedencia={"g1": 1, "g2": 2},
    )

    assert not lidas["a"]["muda_de_grupo"]
    assert lidas["b"]["muda_de_grupo"]
    assert lidas["b"]["frente"]["inscricao_id"] == "a"


def test_o_mesmo_par_tem_motivo_por_lista():
    """EC-5: fora do grupo de três, o primeiro critério não separa mais ninguém."""
    fabio, joao = (
        pessoa("fabio", meses=36, nascimento=1979),
        pessoa("joao", meses=36, nascimento=1984),
    )

    na_reserva = razoes([fabio, joao])

    assert na_reserva["fabio"]["criterio"]["id"] == "c2"


@pytest.mark.parametrize("ausente", ["ULTIMO_NO_CRITERIO", "CRITERIO_NAO_SE_APLICA"])
@pytest.mark.parametrize("semente", range(12))
def test_a_razao_dita_separa_de_fato_as_duas_pessoas(semente, ausente):
    """SC-6600, sem o motor: a pessoa à frente vence pelo critério dito, e por nenhum anterior."""
    dado = random.Random(semente)

    def talvez(valor):
        # Rara de propósito: onde o critério se desliga por ausência, uma só desliga o grupo.
        return None if dado.random() < 0.02 else valor

    criterios = [
        criterio(1, MAIOR, MESES, ausente),
        criterio(2, NA_ETAPA, ETAPA, ausente),
        criterio(3, MENOR, NASCIMENTO, ausente),
    ]
    pessoas = [
        pessoa(
            f"p{n:03d}",
            str(dado.randint(1, 6)),
            meses=talvez(dado.randint(0, 3)),
            na_etapa=talvez(dado.randint(0, 3)),
            nascimento=talvez(dado.randint(1970, 1974)),
        )
        for n in range(120)
    ]
    linhas = ordenar_com_trajetoria(pessoas, criterios)
    assert explicacao.chave_da_ordem(linhas) == explicacao.chave_da_ordem(
        ordenar(pessoas, criterios)
    )

    def valor(c, p):
        alvo = c["parameters"]
        return (
            p["pontuacoes"].get(alvo["stageId"])
            if "stageId" in alvo
            else p["fatos"].get(alvo["factId"])
        )

    vistos = 0
    for item, razao in zip(linhas, explicacao.razoes(linhas), strict=True):
        if razao["especie"] == explicacao.PELA_NOTA:
            assert razao["mesma_nota"] == 0
            continue
        if razao["especie"] == explicacao.DIVIDIDA:
            continue
        frente, atras = (
            (razao["frente"], item)
            if razao["especie"] == explicacao.PELO_CRITERIO
            else (item, razao["seguinte"])
        )
        vistos += 1
        assert frente["pontuacao"] == atras["pontuacao"]
        a, b = valor(razao["criterio"], frente), valor(razao["criterio"], atras)
        assert a is not None, "quem não tem o valor não fica à frente por ele"
        if b is not None:
            assert a < b if razao["criterio"]["type"] == MENOR else a > b
        for anterior in razao["antes"]:
            x, y = valor(anterior, frente), valor(anterior, atras)
            assert x == y or ausente == "CRITERIO_NAO_SE_APLICA"
    assert vistos > 20, "a população sorteada precisa ter empates"


# --- a comparação ----------------------------------------------------------------------------


def _comparacao(pessoas, nome, criterios=CRITERIOS, **recorte):
    linhas = ordenar_com_trajetoria(pessoas, criterios)
    item = next(p for p in linhas if p["inscricao_id"] == nome)
    return explicacao.comparacao(item, criterios, {p["inscricao_id"]: p for p in linhas}, **recorte)


def test_a_comparacao_so_traz_o_valor_que_entrou_na_conta_de_cada_um():
    """FR-13008: a data de nascimento de quem a experiência já separou não aparece."""
    tabela = _comparacao(
        [
            pessoa("giovana", meses=46, nascimento=1981),
            pessoa("fabio", meses=36, nascimento=1979),
            pessoa("joao", meses=36, nascimento=1984),
        ],
        "fabio",
    )

    aplicados = {
        linha["pessoa"]["inscricao_id"]: [v["aplicado"] for v in linha["valores"]]
        for linha in tabela["linhas"]
    }
    assert aplicados == {
        "giovana": [True, False],
        "fabio": [True, True],
        "joao": [True, True],
    }
    assert tabela["efeitos"] == [explicacao.SEPAROU, explicacao.SEPAROU]


def test_o_criterio_que_ninguem_usou_e_dito_como_dispensado():
    tabela = _comparacao(
        [pessoa("a", meses=2, nascimento=1990), pessoa("b", meses=1, nascimento=1980)], "a"
    )

    assert tabela["efeitos"] == [explicacao.SEPAROU, explicacao.NAO_FOI_PRECISO]


def test_a_comparacao_recorta_a_vizinhanca():
    tabela = _comparacao([pessoa(f"p{n:02d}", meses=100 - n) for n in range(40)], "p10")

    assert [linha["pessoa"]["inscricao_id"] for linha in tabela["linhas"]] == [
        "p08",
        "p09",
        "p10",
        "p11",
        "p12",
        "p13",
    ]
    assert (tabela["total"], tabela["outras"]) == (40, 34)


def test_sem_mesma_nota_nao_ha_comparacao():
    assert _comparacao([pessoa("a", "2"), pessoa("b", "1")], "a") is None


# --- a conta ---------------------------------------------------------------------------------

ETAPAS = {
    ETAPA: {"id": ETAPA, "name": "Prova", "weight": "3.0000", "forma": "PONTUADA"},
    OUTRA_ETAPA: {"id": OUTRA_ETAPA, "name": "Títulos", "weight": "1.0000", "forma": "PONTUADA"},
    PORTA: {"id": PORTA, "name": "Requisitos", "forma": "DECISORIA"},
}


def marco(*etapas, operacao="MEDIA_PONDERADA", normaliza="NENHUMA", escala=2):
    return {
        "stages": list(etapas),
        "operation": operacao,
        "normalization": normaliza,
        "rounding": {"scale": escala, "mode": "MEIO_PARA_CIMA"},
    }


def test_a_conta_da_media_ponderada_fecha_na_nota():
    notas = {ETAPA: Decimal("74"), OUTRA_ETAPA: Decimal("71"), PORTA: None}
    lida = explicacao.conta(marco(PORTA, ETAPA, OUTRA_ETAPA), ETAPAS, notas, Decimal("73.25"))

    assert [(p["nome"], p["produto"]) for p in lida["parcelas"]] == [
        ("Prova", Decimal("222")),
        ("Títulos", Decimal("71")),
    ]
    assert (lida["total"], lida["divisor"], lida["pontuacao"]) == (293, 4, Decimal("73.25"))
    assert not lida["arredondou"] and not lida["simples"]


def test_a_conta_diz_quando_arredondou():
    notas = {ETAPA: Decimal("74"), OUTRA_ETAPA: Decimal("71")}
    lida = explicacao.conta(marco(ETAPA, OUTRA_ETAPA, escala=1), ETAPAS, notas, Decimal("73.3"))

    assert lida["arredondou"]


def test_uma_etapa_de_peso_um_nao_tem_conta_a_mostrar():
    lida = explicacao.conta(
        marco(OUTRA_ETAPA, operacao="SOMA_PONDERADA"),
        ETAPAS,
        {OUTRA_ETAPA: Decimal("49")},
        Decimal("49"),
    )

    assert lida["simples"]


def test_a_conta_que_nao_chega_a_nota_mostrada_nao_e_devolvida():
    notas = {OUTRA_ETAPA: Decimal("49")}

    assert explicacao.conta(marco(OUTRA_ETAPA), ETAPAS, notas, Decimal("50")) is None


def test_marco_so_de_decisoes_nao_tem_nota():
    assert explicacao.conta(marco(PORTA), ETAPAS, {PORTA: None}, None) is None
