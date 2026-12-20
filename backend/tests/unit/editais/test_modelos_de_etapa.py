"""Os modelos de etapa e as decisões a confirmar, sem banco (199).

O que se prende aqui é o domínio: o catálogo tem os valores da v3 (a *Tabela dos modelos* da spec),
o contexto de cada decisão é o que a FR-10142 diz, e a confirmação dada num contexto não vale noutro
(D-005). As transições são percorridas a partir de cada modelo, como o SC-3901 pede.
"""

from decimal import Decimal
from itertools import product

import pytest

from processo_seletivo.editais.domain import modelos_de_etapa as m
from processo_seletivo.editais.domain.validation import Severity



def test_o_catalogo_tem_os_seis_modelos_na_ordem_da_escolha():
    """FR-10100, FR-10101: seis modelos; "Em branco" é a ausência de modelo."""
    assert list(m.MODELOS) == [
        "entrevista",
        "heteroidentificacao",
        "analise_documental",
        "analise_de_titulos",
        "prova_objetiva",
        "prova_didatica",
    ]


@pytest.mark.parametrize(
    "chave, nome, forma",
    [
        ("entrevista", "Entrevista", m.PONTUADA),
        ("heteroidentificacao", "Verificação da autodeclaração", m.DECISORIA),
        ("analise_documental", "Análise documental", m.DECISORIA),
        ("analise_de_titulos", "Prova de Títulos", m.PONTUADA),
        ("prova_objetiva", "Prova objetiva", m.PONTUADA),
        ("prova_didatica", "Prova didática", m.PONTUADA),
    ],
)
def test_os_valores_sugeridos_sao_os_da_tabela(chave, nome, forma):
    """FR-10103, FR-10107: o nome da Etapa, e não o do modelo; a forma; as pontuadas em 100 e peso 1."""
    valores = m.MODELOS[chave].valores
    assert valores["name"] == nome
    assert valores["forma"] == forma
    if forma == m.PONTUADA and chave != "analise_de_titulos":
        assert (valores["maximumScore"], valores["weight"]) == (Decimal("100"), Decimal("1"))
        assert valores["classificatory"] is True


def test_a_heteroidentificacao_traz_os_tres_pareceres_e_a_unanimidade():
    valores = m.MODELOS["heteroidentificacao"].valores
    assert valores["evaluationsPerRegistration"] == 3
    assert valores["deliberationRule"] == "UNANIMOUS_FOR_FAVORABLE"
    assert valores["ownResultPublication"] is True
    assert valores["modalityCodes"] == []
    assert (valores["rotuloFavoravel"], valores["rotuloDesfavoravel"]) == ("Deferido", "Indeferido")


def test_o_barema_da_prova_de_titulos_soma_a_maxima():
    modelo = m.MODELOS["analise_de_titulos"]
    assert [c["name"] for c in modelo.criterios] == [
        "Especialização",
        "Mestrado",
        "Doutorado",
        "Experiência na função",
    ]
    assert sum(c["maximumScore"] for c in modelo.criterios) == modelo.valores["maximumScore"]


def test_os_modelos_so_usam_campos_que_o_cartao_ja_tem():
    """FR-10104: nenhum campo novo."""
    do_cartao = {
        "name",
        "forma",
        "rotuloFavoravel",
        "rotuloDesfavoravel",
        "maximumScore",
        "weight",
        "eliminatory",
        "classificatory",
        "modalityCodes",
        "evaluationsPerRegistration",
        "deliberationRule",
        "ownResultPublication",
    }
    for modelo in m.MODELOS.values():
        assert set(modelo.valores) <= do_cartao, modelo.chave


# --- visíveis, contexto, pendentes -------------------------------------------------------------


def _etapa(forma=m.PONTUADA, codigos=None, eliminatoria=False, minima=None):
    return {
        "id": "e1",
        "name": "Etapa",
        "forma": forma,
        "modalityCodes": codigos,
        "eliminatory": eliminatoria,
        "minimumScore": minima,
    }


def test_as_decisoes_visiveis_seguem_a_configuracao():
    assert m.visiveis(_etapa()) == [m.ELIMINATORIA]
    assert m.visiveis(_etapa(m.DECISORIA, None, True)) == []
    assert m.visiveis(_etapa(m.DECISORIA, ["PP"], True)) == [
        m.EFEITO_DESFAVORAVEL,
        m.EFEITO_DA_AUSENCIA,
    ]
    assert m.visiveis(_etapa(m.PONTUADA, ["PP"], True)) == [
        m.ELIMINATORIA,
        m.EFEITO_DESFAVORAVEL,
        m.EFEITO_DA_AUSENCIA,
    ]
    # A pontuada restrita que não elimina não declara efeito (FR-7002 da 164).
    assert m.visiveis(_etapa(m.PONTUADA, ["PP"], False)) == [m.ELIMINATORIA]


def test_o_contexto_dos_efeitos_e_a_forma_e_as_modalidades_ordenadas():
    """FR-10142: a ordem das marcas não muda o contexto; outra Modalidade muda."""
    a = m.contexto(_etapa(m.DECISORIA, ["PP", "PCD"], True), m.EFEITO_DESFAVORAVEL)
    b = m.contexto(_etapa(m.DECISORIA, ["PCD", "PP"], True), m.EFEITO_DESFAVORAVEL)
    c = m.contexto(_etapa(m.DECISORIA, ["PP"], True), m.EFEITO_DESFAVORAVEL)
    assert a == b != c


def test_sem_registro_nada_e_pendente():
    """FR-10106: a Etapa em branco é o cartão de hoje."""
    assert m.pendentes(_etapa(), None) == []
    assert m.pendentes(_etapa(), {"modelo": "", "confirmadas": {}}) == []


def test_sim_sem_nota_minima_e_pendente_mesmo_confirmado():
    etapa = _etapa(eliminatoria=True)
    registro = {"modelo": "entrevista", "confirmadas": {m.ELIMINATORIA: m.PONTUADA}}
    assert m.pendentes(etapa, registro) == [m.ELIMINATORIA]
    assert m.pendentes({**etapa, "minimumScore": Decimal("60")}, registro) == []
    assert "nota mínima não foi informada" in m.mensagem(etapa, m.ELIMINATORIA)


FORMAS = (m.PONTUADA, m.DECISORIA)
ALCANCES = (None, ["PP"], ["PCD"], ["PP", "PCD"])


@pytest.mark.parametrize("chave", list(m.MODELOS))
def test_toda_decisao_visivel_de_um_modelo_nasce_pendente(chave):
    """SC-3901: de cada modelo, em toda combinação de forma, alcance e caráter, a decisão visível
    sem confirmação é pendente — nunca nasce com o padrão."""
    registro = {"modelo": chave, "confirmadas": {}}
    base = m.MODELOS[chave].valores
    for forma, codigos, eliminatoria in product(FORMAS, ALCANCES, (True, False)):
        etapa = {
            **base,
            "id": "e",
            "forma": forma,
            "modalityCodes": codigos,
            "eliminatory": eliminatoria,
            "minimumScore": Decimal("1"),
        }
        assert m.pendentes(etapa, registro) == m.visiveis(etapa)


@pytest.mark.parametrize("chave", list(m.MODELOS))
def test_a_confirmacao_vale_no_contexto_e_se_renova_quando_ele_muda(chave):
    """FR-10114, D-005: confirmada num contexto, a decisão não vale noutro; voltar ao contexto em
    que foi dada não a ressuscita na gravação, porque a gravação que a viu escondida não a guarda."""
    base = {**m.MODELOS[chave].valores, "id": "e", "minimumScore": Decimal("1")}
    for forma, codigos in product(FORMAS, ALCANCES):
        antes = {**base, "forma": forma, "modalityCodes": codigos, "eliminatory": True}
        confirmadas = m.confirmadas_na_gravacao(antes, set(m.visiveis(antes)), {})
        registro = {"modelo": chave, "confirmadas": confirmadas}
        assert m.pendentes(antes, registro) == []
        for outra_forma, outros in product(FORMAS, ALCANCES):
            depois = {**antes, "forma": outra_forma, "modalityCodes": outros}
            for campo in m.visiveis(depois):
                mesmo = m.contexto(depois, campo) == confirmadas.get(campo)
                assert (campo in m.pendentes(depois, registro)) is (not mesmo)


def test_o_oculto_antigo_com_resposta_nao_confirma():
    """R-005: a opção que ficou marcada de outro contexto (sem JavaScript) não vale."""
    etapa = _etapa(m.DECISORIA, ["PCD"], True)
    antigo = m.contexto(_etapa(m.DECISORIA, ["PP"], True), m.EFEITO_DESFAVORAVEL)
    respondidas = {m.EFEITO_DESFAVORAVEL, m.EFEITO_DA_AUSENCIA}
    confirmadas = m.confirmadas_na_gravacao(
        etapa, respondidas, {m.EFEITO_DESFAVORAVEL: antigo, m.EFEITO_DA_AUSENCIA: ""}
    )
    assert m.EFEITO_DESFAVORAVEL not in confirmadas
    assert m.EFEITO_DA_AUSENCIA in confirmadas


def test_os_achados_impedem_e_apontam_o_campo():
    """FR-10143: impeditivo, com o caminho que leva ao passo Etapas."""
    achados = m.achados(
        [_etapa(m.DECISORIA, ["PP"], True)],
        {"e1": {"modelo": "heteroidentificacao", "confirmadas": {}}},
    )
    assert [(a.severity, a.path) for a in achados] == [
        (Severity.BLOCKING_ERROR, "/stages/id=e1/unfavorableOutcomeEffect"),
        (Severity.BLOCKING_ERROR, "/stages/id=e1/absenceEffect"),
    ]
    assert all(a.code == m.DECISAO_A_CONFIRMAR for a in achados)
