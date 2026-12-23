"""A forma de cada Perfil e Evento do conteúdo publicado.

Cinco dimensões — presença, tipo, nulabilidade, formato e as restrições que o contrato já escreve —
e a fronteira que as separa do que **não** é violação: valor vazio admissível, nulo onde se admite
nulo, e campo que o contrato não declara.
"""

import pytest

from processo_seletivo.editais.domain import validation as v
from processo_seletivo.editais.domain.validation import blocking_findings, validate_for_publication
from tests.fixtures.snapshot import (
    AUSENTE,
    PERFIL,
    VIOLACOES_DE_EVENTO,
    VIOLACOES_DE_PERFIL,
    com_violacao,
    conteudo_normativo,
    perfil_mutilado,
)

P1 = PERFIL["A"]


def impeditivos(conteudo):
    return blocking_findings(validate_for_publication(conteudo))


# --- As cinco violações ---------------------------------------------------------------------


@pytest.mark.parametrize(("rotulo", "campo", "valor"), VIOLACOES_DE_PERFIL)
def test_cada_violacao_no_perfil_e_erro_impeditivo(rotulo, campo, valor):
    conteudo = com_violacao(conteudo_normativo(), "profiles", 0, campo, valor)
    # **Total mutilado leva o quadro junto** (027). A linha geral é a projeção do total, e um total
    # inválido a torna incoerente por consequência — a conferência da soma acusaria o quadro além
    # do campo, e o que este teste isola é a violação de forma, uma por vez. Tirar o quadro é
    # coerente com o que se está simulando: um Perfil cujo total não é um total. Quem garante que
    # a ausência não vira uma segunda acusação é `_linha_geral_exigida`, que se cala sobre total
    # malformado ou negativo pela mesma razão.
    if campo == "immediateVacancies":
        conteudo["profiles"][0]["vacancyTable"] = []
    achados = impeditivos(conteudo)

    assert len(achados) == 1, rotulo
    assert achados[0].path.endswith(f"/{campo}")
    assert campo in achados[0].message or "identificador" in achados[0].message


@pytest.mark.parametrize(("rotulo", "campo", "valor"), VIOLACOES_DE_EVENTO)
def test_cada_violacao_no_evento_e_erro_impeditivo(rotulo, campo, valor):
    achados = impeditivos(com_violacao(conteudo_normativo(), "schedule", 0, campo, valor))

    assert len(achados) == 1, rotulo
    assert achados[0].path.startswith("/schedule/id=")


@pytest.mark.parametrize(
    ("campo", "valor", "codigo"),
    [
        ("name", AUSENTE, v.CAMPO_AUSENTE),
        ("name", [], v.TIPO_INVALIDO),
        ("locality", None, v.NULO_INVALIDO),
        ("id", "não-é-uuid", v.FORMATO_INVALIDO),
        ("immediateVacancies", -3, v.RESTRICAO_VIOLADA),
        ("reserveType", "QUALQUER", v.RESTRICAO_VIOLADA),
    ],
)
def test_o_achado_diz_qual_violacao_ocorreu(campo, valor, codigo):
    """FR-011: sem isto, quem recebe sabe onde e não sabe o quê."""
    achados = impeditivos(com_violacao(conteudo_normativo(), "profiles", 0, campo, valor))

    assert achados[0].code == codigo


def test_booleano_nao_conta_como_numero():
    """`bool` é subclasse de `int` em Python, e `True` não é um número de vagas."""
    achados = impeditivos(
        com_violacao(conteudo_normativo(), "profiles", 0, "immediateVacancies", True)
    )

    assert achados[0].code == v.TIPO_INVALIDO


def test_o_perfil_reduzido_aos_campos_de_entrada_e_recusado():
    """O caso que motivou a feature: cada campo é plausível, e o conjunto não é um Perfil."""
    conteudo = conteudo_normativo()
    conteudo["profiles"][0] = perfil_mutilado(P1)

    ausentes = {a.path.rsplit("/", 1)[1] for a in impeditivos(conteudo)}
    assert ausentes == {
        "description",
        "requirements",
        "reserveLimit",
        "locality",
        "duties",
        "workload",
        "compensation",
        "classificationInformation",
        "callInformation",
        "competitionModalities",
        # As duas da versão 7: um Perfil reduzido aos campos de entrada também não as tem, e o
        # conteúdo publicado não admite campo opcional.
        "declaredFacts",
        "classificationMilestones",
        # A da versão 12, pela mesma razão: opcional no rascunho, obrigatória no publicado, porque
        # duas grafias para a ausência é o que a versão canônica existe para não admitir.
        "vacancyTable",
        # A da versão 13, pela mesma razão de novo: o Perfil publicado diz **sempre** qual das suas
        # Modalidades é a ampla concorrência, ainda que a resposta seja `null` (014, FR-231).
        "generalCompetitionModalityId",
        # A da versão 14, e a razão não muda: o Perfil publicado diz **sempre** sob qual gatilho a
        # vaga reservada reverte, e `null` é a declaração de que não reverte (016, FR-245).
        "vacancyReversion",
        # A da versão 27 (184), e a razão é a mesma: `null` é a declaração de que o Edital não
        # publica a sequência de convocação.
        "convocationSequence",
        # A da versão 15, e a razão continua a mesma: o Perfil publicado diz **sempre** como
        # comunica a convocação, e `null` é a declaração de que não disse (019, FR-287).
        "callForm",
        # As da versão 32 (217): `null` é a declaração de que o Edital não disse como se atende.
        "callAttendance",
        "callAttendanceEventId",
    }


def test_item_que_nem_objeto_e_tem_caminho_posicional():
    conteudo = conteudo_normativo()
    conteudo["profiles"][1] = "nem é objeto"

    achados = impeditivos(conteudo)
    assert achados[0].code == v.TIPO_INVALIDO
    assert achados[0].path == "/profiles/1"


# --- O que NÃO é violação -------------------------------------------------------------------


def test_valor_vazio_admissivel_nao_e_ausencia():
    """FR-007: lista vazia continua sendo lista, e texto em branco continua sendo texto."""
    conteudo = conteudo_normativo()
    conteudo["profiles"][0].update(
        description="",
        locality="",
        requirements=[],
        classificationInformation={},
        callInformation={},
        competitionModalities=[],
    )

    assert impeditivos(conteudo) == []


def test_nulo_onde_se_admite_nulo_passa():
    conteudo = conteudo_normativo()
    conteudo["profiles"][0]["reserveLimit"] = None
    conteudo["schedule"][0]["endAt"] = None

    assert impeditivos(conteudo) == []


def test_campo_que_o_contrato_nao_declara_e_aceito():
    """FR-008: recusar o desconhecido tornaria toda evolução de esquema uma quebra."""
    conteudo = conteudo_normativo()
    conteudo["profiles"][0]["campoQueAindaNaoExiste"] = {"qualquer": "coisa"}
    conteudo["schedule"][0]["outroCampoNovo"] = 1

    assert impeditivos(conteudo) == []


def test_a_forma_das_modalidades_nao_e_verificada():
    """Limite declarado.

    A verificação alcança Perfil e Evento; a coleção de Modalidades é conferida como lista, e nada
    sobre o que há dentro dela.
    """
    conteudo = conteudo_normativo()
    conteudo["profiles"][0]["competitionModalities"] = [{"sem": "forma"}]

    assert impeditivos(conteudo) == []


def test_conteudo_integro_nao_produz_achado_impeditivo():
    assert impeditivos(conteudo_normativo()) == []


# --- O caminho ------------------------------------------------------------------------------


def test_o_caminho_nomeia_a_entidade_pela_chave():
    """FR-011: quem recebe identifica o Perfil sem consultar a versão vigente."""
    achados = impeditivos(com_violacao(conteudo_normativo(), "profiles", 2, "name", AUSENTE))

    assert achados[0].path == f"/profiles/id={PERFIL['C']}/name"


@pytest.mark.parametrize("colecao", ["profiles", "schedule"])
def test_colecao_que_nao_e_lista_e_violacao_e_nao_silencio(colecao):
    """Um objeto no lugar da coleção não produzia achado nenhum.

    A condição de raiz olha se a coleção é *truthy*, e um objeto não vazio é. O laço por entidade
    não tinha o que percorrer. Resultado: zero achados para um snapshot que nenhuma consulta
    pública conseguiria projetar — e a `004` só impede isso pelo caminho da Retificação.
    """
    conteudo = conteudo_normativo()
    conteudo[colecao] = {"truthy": "object"}

    achados = impeditivos(conteudo)
    assert [(a.code, a.path) for a in achados] == [(v.TIPO_INVALIDO, f"/{colecao}")]


@pytest.mark.parametrize("colecao", ["profiles", "schedule"])
def test_colecao_ausente_continua_sendo_assunto_da_raiz(colecao):
    """Ausência já tem quem a reporte; dois achados para o mesmo defeito seriam ruído."""
    conteudo = conteudo_normativo()
    del conteudo[colecao]

    codigos = [a.code for a in impeditivos(conteudo)]
    assert codigos == [f"{colecao}_required"]


@pytest.mark.parametrize("item", ["texto", 123, None, ["lista"]])
def test_modalidade_que_nao_e_objeto_e_violacao(item):
    """O contrato declara `items: { type: object }`; conferi-lo é aplicar, não inventar.

    A forma de dentro da Modalidade continua sem verificação — este teste é sobre o item ser
    objeto, e não sobre o que há nele.
    """
    conteudo = conteudo_normativo()
    conteudo["profiles"][0]["competitionModalities"] = [item]

    achados = impeditivos(conteudo)
    assert achados[0].code == v.TIPO_INVALIDO
    assert achados[0].path.endswith("/competitionModalities")


@pytest.mark.parametrize(
    ("valor", "por_que"),
    [
        ("2026-08-30", "sem hora"),
        ("2026-08-30T10:00:00", "sem fuso"),
        ("10:00:00", "sem data"),
        ("ontem", "não é instante"),
        ("2026-W35-7T10:00:00+00:00", "data de semana, que o parser ISO aceita"),
        ("2026-08-30 10:00:00+00:00", "espaço no lugar do T"),
        ("20260830T100000+0000", "formato básico"),
        ("2026-08-30T10:00:00Z", "Z no lugar do deslocamento — o sistema nunca o escreve"),
        ("2026-08-30t10:00:00z", "minúsculas, que o RFC permite e o sistema não produz"),
        ("2026-02-30T10:00:00+00:00", "forma certa, dia inexistente"),
    ],
)
def test_instante_incompleto_e_violacao_de_formato(valor, por_que):
    """A forma canônica do instante, e por que o parser sozinho não bastava.

    `datetime.fromisoformat` é parser de ISO 8601, não validador de instante: aceita data isolada,
    instante ingênuo, data de semana, formato básico e espaço no lugar do `T`. O padrão declarado no
    contrato recusa tudo isso. E o padrão sozinho aceitaria `2026-02-30`, que tem a forma certa e
    não é um dia — quem a recusa é o parser. Os dois juntos, e nenhum basta.
    """
    conteudo = com_violacao(conteudo_normativo(), "schedule", 0, "startAt", valor)

    assert impeditivos(conteudo)[0].code == v.FORMATO_INVALIDO, por_que


@pytest.mark.parametrize(
    "valor",
    [
        "2026-08-30T10:00:00+00:00",
        "2026-08-30T10:00:00-03:00",
        "2026-10-01T12:00:37.482913+00:00",
    ],
)
def test_instante_com_data_hora_e_fuso_passa(valor):
    conteudo = com_violacao(conteudo_normativo(), "schedule", 0, "startAt", valor)

    assert impeditivos(conteudo) == []


def test_a_linha_do_quadro_tem_a_forma_declarada_verificada():
    """A única coleção aninhada cuja forma de dentro é conferida, e a razão é a soma (025, R-013).

    `competitionModalities` não a declara; o quadro declara, porque a linha carrega um número que a
    conferência da FR-161 vai somar — e somar campo não verificado é somar o que ninguém garantiu
    ser inteiro.
    """
    conteudo = conteudo_normativo()
    conteudo["profiles"][0]["vacancyTable"] = [
        {"id": "não-é-uuid", "modalityId": None, "immediateVacancies": "56"}
    ]

    achados = impeditivos(conteudo)
    codigos = {achado.code for achado in achados}

    assert v.FORMATO_INVALIDO in codigos, "o `id` da linha é uuid"
    assert v.TIPO_INVALIDO in codigos, "a quantidade é inteiro, e não texto"
    assert all(achado.path.startswith("/profiles/id=") for achado in achados)


def test_a_linha_geral_do_quadro_admite_modalidade_nula():
    """`NULL` na modalidade **é** a ampla concorrência, e não campo faltando (D-002, D-004)."""
    conteudo = conteudo_normativo()
    conteudo["profiles"][0]["vacancyTable"] = [
        {"id": P1, "modalityId": None, "immediateVacancies": 1}
    ]

    assert [a for a in impeditivos(conteudo) if "vacancyTable" in a.path] == []


# --- Requisito de participação: uma exigência por item, e com texto -------------------------


@pytest.mark.parametrize(
    ("requisito", "codigo"),
    [
        ("Diploma\nRegistro no conselho", "requirement_multiline"),
        ("Diploma\r\nRegistro no conselho", "requirement_multiline"),
        ("", "requirement_blank"),
        ("   ", "requirement_blank"),
    ],
)
def test_requisito_que_a_tela_nao_representa_nao_publica(requisito, codigo):
    """A mesma régua dos dois lados (026, achado da revisão final do PR #114).

    A Retificação oferece a lista numa caixa de texto, uma exigência por linha. O item com quebra
    dentro volta partido em dois; o item em branco não volta — a conversão descarta a linha vazia.
    Publicar qualquer um dos dois é publicar norma que o canal do ator não alcança, e a recusa da
    quebra sem a do branco fechava só metade da porta.
    """
    conteudo = conteudo_normativo()
    conteudo["profiles"][0]["requirements"] = ["Diploma de graduação", requisito]

    assert codigo in {f.code for f in impeditivos(conteudo)}


def test_lista_vazia_de_requisitos_continua_legitima():
    """Não exigir nada é `[]`, e não um item sem texto."""
    conteudo = conteudo_normativo()
    conteudo["profiles"][0]["requirements"] = []

    assert not [f for f in impeditivos(conteudo) if f.code.startswith("requirement_")]
