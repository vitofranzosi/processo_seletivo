"""O Edital publicado basta para reconstruir a ordem que o sistema calculou (E2E15-004/005/008).

O ato de classificação sempre foi reprodutível *por dentro*. O que a auditoria exploratória da
`015` mostrou é que ele não era reconstituível **a partir do papel**: o documento imprimia
"2º maior valor declarado" sem dizer de quê, nunca lia `declaredFacts`, e trazia "soma ponderada"
sem a escala, o modo de arredondamento, a normalização nem os pesos das Etapas que combina. Um
candidato — ou um juiz — que lesse só o documento oficial não chegava ao mesmo resultado.

**Na redação 2 desde a `069`** (contrato de redação, §1 a §5): os pares viraram frases, e cada
caso afirma a frase nova com a mesma força com que afirmava a antiga — o mesmo parâmetro, o mesmo
alvo, a mesma ausência. A redação 1 está presa, variante por variante, em
`test_redacao_das_frases.py`.

O que se prova aqui é isso, e nada mais forte: que cada parâmetro que fecha a conta está no
documento, junto da regra que o usa, escrito com os **nomes publicados**. As garantias que este
trabalho não pode quebrar — nenhum identificador técnico no papel, decimais em português —
continuam afirmadas em `test_pdf.py` e em `tests/contract/test_documento_publicado.py`; aqui elas
reaparecem apenas sobre o conteúdo novo, que é onde passariam a poder vazar.
"""

import re

import pytest

from tests.unit.publicacoes.test_pdf import documento, snapshot, texto_de

PERFIL = "33333333-3333-3333-3333-333333333333"
DIDATICA = "77777777-7777-7777-7777-777777777777"
TITULOS = "88888888-8888-8888-8888-888888888888"
ENTREVISTA = "99999999-9999-9999-9999-999999999999"
NASCIMENTO = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
EXPERIENCIA = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
MARCO = "cccccccc-cccc-cccc-cccc-cccccccccccc"

FATOS = [
    {"id": NASCIMENTO, "code": "NASCIMENTO", "label": "Data de nascimento", "type": "DATA"},
    {
        "id": EXPERIENCIA,
        "code": "EXPERIENCIA",
        "label": "Meses de experiência em EaD",
        "type": "INTEIRO",
    },
]

ETAPAS = [
    {
        "id": DIDATICA,
        "name": "Prova didática",
        "order": 1,
        "weight": "2.0000",
        "eliminatory": True,
        "classificatory": True,
        "minimumScore": "7.0000",
        "scheduleEventId": None,
    },
    {
        "id": TITULOS,
        "name": "Análise de títulos",
        "order": 2,
        "weight": "1.0000",
        "eliminatory": False,
        "classificatory": True,
        "minimumScore": None,
        "scheduleEventId": None,
    },
]


def criterio(ordem, tipo, parametros, quando_ausente="ULTIMO_NO_CRITERIO"):
    return {
        "id": f"dddddddd-dddd-dddd-dddd-00000000000{ordem}",
        "order": ordem,
        "type": tipo,
        "parameters": parametros,
        "whenMissing": quando_ausente,
    }


CRITERIOS = [
    criterio(1, "MAIOR_PONTUACAO_NA_ETAPA", {"stageId": DIDATICA}),
    criterio(2, "MAIOR_VALOR_DE_FATO", {"factId": EXPERIENCIA}),
    criterio(3, "MENOR_VALOR_DE_FATO", {"factId": NASCIMENTO}, "CRITERIO_NAO_SE_APLICA"),
]


def marco(**alteracoes):
    base = {
        "id": MARCO,
        "code": "FINAL",
        "name": "Classificação final",
        "stages": [DIDATICA, TITULOS],
        "orderProduction": "POR_PONTUACAO",
        "operation": "SOMA_PONDERADA",
        "normalization": "NENHUMA",
        "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
        "tiebreakers": list(CRITERIOS),
    }
    return {**base, **alteracoes}


def com_classificacao(*, marcos=None, fatos=None, etapas=None):
    """O cenário-base da `015`: um Perfil que declara fatos e publica um marco sobre duas Etapas."""
    base = snapshot()
    perfil = {
        **base["profiles"][0],
        "declaredFacts": FATOS if fatos is None else fatos,
        "classificationMilestones": [marco()] if marcos is None else marcos,
    }
    return snapshot(profiles=[perfil], stages=ETAPAS if etapas is None else etapas)


def texto(conteudo):
    """O texto desenhado, com as quebras de refluxo desfeitas.

    `texto_de` devolve uma linha por linha **desenhada**, e uma frase normativa longa — o critério
    com o alvo e a regra de ausência, a combinação com os pesos — atravessa duas. Afirmá-la contra
    o texto cru faria o teste depender da largura da página, e não do que o documento diz.

    Colapsar espaço em branco só pode criar coincidência, nunca escondê-la: as afirmações de
    ausência ficam mais estritas, não menos.
    """
    return re.sub(r"\s+", " ", texto_de(documento(conteudo)))


# ---------------------------------------------------------------------------
# E2E15-004 — o critério diz o que compara
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("trecho", "porque"),
    [
        ("1º maior pontuação na Etapa “Prova didática”", "o alvo de Etapa vira o nome publicado"),
        (
            "2º maior número de meses de experiência em EaD, informado na inscrição",
            "o alvo de fato vira o rótulo publicado",
        ),
        (
            "3º data de nascimento mais antiga, informada na inscrição",
            "e o de menor valor também — o tipo muda a frase, não a resolução do alvo",
        ),
    ],
)
def test_cada_criterio_de_desempate_nomeia_o_que_compara(trecho, porque):
    """ "2º maior valor declarado" não é regra: é a metade dela.

    `parameters` carrega `stageId` ou `factId` conforme o tipo, e era descartado na tradução do
    enum. O desempate aplicado pelo sistema não era o que o Edital deixava reconstituir.
    """
    assert trecho in texto(com_classificacao()), porque


def test_a_ordem_impressa_e_a_declarada_e_nao_a_posicao_no_conteudo():
    """A norma declara `order`; a posição no array é acidente de gravação.

    Uma Retificação que reordene os critérios endereça por identidade e pode deixar a lista fora
    de ordem. Imprimir a posição faria o documento dizer uma coisa e o cálculo fazer outra.
    """
    invertidos = list(reversed(CRITERIOS))

    escrito = texto(com_classificacao(marcos=[marco(tiebreakers=invertidos)]))

    posicoes = [escrito.index(f"{ordem}º ") for ordem in (1, 2, 3)]
    assert posicoes == sorted(posicoes)
    assert "1º maior pontuação na Etapa “Prova didática”" in escrito


@pytest.mark.parametrize(
    ("quando_ausente", "frase"),
    [
        ("ULTIMO_NO_CRITERIO", "quem não o informar fica em último lugar neste critério"),
        ("CRITERIO_NAO_SE_APLICA", "para quem não o tiver, o critério não se aplica"),
    ],
)
def test_o_criterio_declara_o_que_fazer_na_ausencia_do_valor(quando_ausente, frase):
    """Sem isto, dois candidatos em que um não tem o valor não são separáveis no papel."""
    unico = [criterio(1, "MAIOR_VALOR_DE_FATO", {"factId": EXPERIENCIA}, quando_ausente)]

    assert frase in texto(com_classificacao(marcos=[marco(tiebreakers=unico)]))


# ---------------------------------------------------------------------------
# E2E15-005 — os fatos exigidos são anunciados antes do envio
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("trecho", "porque"),
    [
        ("Na inscrição, informe também:", "o bloco se anuncia"),
        ("• a data de nascimento;", "o fato sai com o rótulo publicado, e o tipo diz a forma"),
        ("• o número de meses de experiência em EaD.", "e o tipo inteiro também"),
    ],
)
def test_o_perfil_anuncia_os_dados_que_a_inscricao_vai_exigir(trecho, porque):
    """O candidato os descobria na tela de revisão, no instante do envio — e são irreversíveis."""
    assert trecho in texto(com_classificacao()), porque


def test_a_data_do_cadastro_sai_fora_da_lista_do_que_se_informa():
    """281: a inscrição a mostra, e não a pergunta."""
    do_cadastro = {**FATOS[0], "type": "NASCIMENTO"}
    frase = "Vale a data de nascimento registrada no cadastro do candidato no momento do envio"

    com_outro = texto(com_classificacao(fatos=[do_cadastro, FATOS[1]]))
    sozinha = texto(com_classificacao(fatos=[do_cadastro]))

    assert "Na inscrição, informe também:" in com_outro and frase in com_outro
    assert "• a data de nascimento" not in com_outro
    assert frase in sozinha and "informe também" not in sozinha


def test_os_dados_exigidos_vem_antes_das_modalidades_e_dos_marcos_que_os_consomem():
    """Quem decide se concorre lê o que a vaga exige antes de ler como ela ordena."""
    escrito = texto(com_classificacao())

    assert (
        escrito.index("Na inscrição, informe também:")
        < escrito.index("Modalidades de concorrência")
        < escrito.index("Regras de classificação")
    )


def test_perfil_sem_fato_declarado_nao_compoe_o_bloco():
    """Título sobre nada afirmaria que a inscrição exige dados que este Edital não declara."""
    assert "Na inscrição, informe também:" not in texto(com_classificacao(fatos=[]))


# ---------------------------------------------------------------------------
# E2E15-008 — os parâmetros que fecham a conta
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("trecho", "porque"),
    [
        (
            "A nota final é a soma das pontuações nas Etapas “Prova didática” (peso 2) e "
            "“Análise de títulos” (peso 1), cada uma multiplicada pelo seu peso.",
            "o peso de cada Etapa aparece junto da regra que o usa, e não só na seção da Etapa",
        ),
        ("A ordem de classificação segue a nota final.", "a forma da ordem é declarada"),
        (
            "A nota final é arredondada para 2 casas decimais; a partir da metade, arredonda-se "
            "para cima.",
            "a escala e o modo saem do snapshot para o papel, por extenso e não como enum",
        ),
    ],
)
def test_o_marco_publica_o_que_basta_para_refazer_a_conta(trecho, porque):
    """Com duas Etapas de peso 1 e 2, a nota combinada não era reconstruível a partir do papel."""
    assert trecho in texto(com_classificacao()), porque


NORMALIZADA = "Depois, o resultado é dividido pela soma dos pesos."


@pytest.mark.parametrize(
    ("normalizacao", "declarada"),
    [("NENHUMA", False), ("PELA_SOMA_DOS_PESOS", True)],
)
def test_a_normalizacao_sai_por_extenso(normalizacao, declarada):
    """A normalização declarada é um passo da conta, e sai como passo; sem ela, não há passo."""
    escrito = texto(com_classificacao(marcos=[marco(normalization=normalizacao)]))

    assert (NORMALIZADA in escrito) is declarada
    assert normalizacao not in escrito


@pytest.mark.parametrize(
    ("arredondamento", "frase"),
    [
        (
            {"scale": 0, "mode": "TRUNCAR"},
            "arredondada para um número inteiro, desprezando-se as casas decimais.",
        ),
        (
            {"scale": 1, "mode": "MEIO_PARA_PAR"},
            "arredondada para 1 casa decimal; na metade exata, arredonda-se para o algarismo par "
            "mais próximo.",
        ),
        (
            {"scale": 4, "mode": "MEIO_PARA_CIMA"},
            "arredondada para 4 casas decimais; a partir da metade, arredonda-se para cima.",
        ),
    ],
)
def test_a_escala_e_o_modo_do_arredondamento_saem_em_portugues(arredondamento, frase):
    """`ROUND_HALF_UP` é da biblioteca e `MEIO_PARA_CIMA` é do snapshot: o Edital escreve a
    frase."""
    escrito = texto(com_classificacao(marcos=[marco(rounding=arredondamento)]))

    assert frase in escrito
    assert arredondamento["mode"] not in escrito


def test_o_peso_fracionario_do_marco_sai_com_virgula():
    """A forma canônica de quatro casas é do snapshot; o peso repetido aqui segue a mesma
    régua."""
    fracionaria = [{**ETAPAS[0], "weight": "1.7500"}, ETAPAS[1]]

    escrito = texto(com_classificacao(etapas=fracionaria))

    assert "“Prova didática” (peso 1,75)" in escrito
    assert not re.search(r"\d\.\d{4}\b", escrito)


def test_etapa_decisoria_enumerada_e_porta_e_nao_ganha_peso():
    """Ela não produz número e não contribui com grandeza (FR-074) — dizer "peso" seria inventar."""
    porta = [
        {**ETAPAS[0], "weight": None, "forma": "DECISORIA", "rotuloFavoravel": "Deferida"},
        ETAPAS[1],
    ]

    escrito = texto(com_classificacao(etapas=porta))

    assert "A Etapa “Prova didática” não entra na conta: ela não dá pontos." in escrito
    assert "“Prova didática” (peso" not in escrito


def test_perfil_sem_marco_nao_compoe_o_bloco():
    assert "Regras de classificação" not in texto(com_classificacao(marcos=[]))


# ---------------------------------------------------------------------------
# O que a resolução dos alvos não pode produzir
# ---------------------------------------------------------------------------


def test_alvo_inexistente_nao_derruba_o_documento_e_nao_imprime_identificador():
    """A publicação recusa o critério pendurado (FR-017); a prévia de um rascunho, não.

    Compor tinha de continuar possível, e a lacuna tinha de ficar legível: trocar um alvo ausente
    pelo UUID que o snapshot guarda seria substituir uma falta que se lê por uma que ninguém sabe
    ler — e violaria a garantia de que nenhum estado interno de entidade chega ao papel.
    """
    perdidos = [
        criterio(1, "MAIOR_PONTUACAO_NA_ETAPA", {"stageId": ENTREVISTA}),
        criterio(2, "MAIOR_VALOR_DE_FATO", {"factId": ENTREVISTA}),
        criterio(3, "MENOR_VALOR_DE_FATO", {}),
    ]

    escrito = texto(com_classificacao(marcos=[marco(tiebreakers=perdidos)]))

    assert "1º maior pontuação na Etapa não identificada neste Edital" in escrito
    assert "2º maior valor de dado não identificado neste Edital" in escrito
    assert "3º menor valor de dado não identificado neste Edital" in escrito
    assert ENTREVISTA not in escrito


def test_etapa_enumerada_que_o_edital_nao_carrega_e_dita_como_ausente():
    """Deixá-la cair em silêncio faria o documento anunciar uma combinação menor do que a regra."""
    escrito = texto(com_classificacao(marcos=[marco(stages=[DIDATICA, ENTREVISTA])]))

    assert "“Prova didática” (peso 2) e Etapa não identificada neste Edital" in escrito
    assert ENTREVISTA not in escrito


def test_nenhum_identificador_tecnico_da_classificacao_chega_ao_papel():
    """A garantia de `test_a_declaracao_de_integridade_identifica_sem_expor_uuid`, sobre o novo.

    O marco, os critérios e os fatos entraram no documento carregando `id` — que é exatamente o
    caminho por onde um UUID passaria a vazar sem que nenhum teste anterior notasse.
    """
    escrito = texto(com_classificacao())

    assert not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", escrito)


def test_nenhuma_grafia_de_enum_do_marco_chega_ao_papel():
    escrito = texto(com_classificacao())

    for enumeracao in (
        "SOMA_PONDERADA",
        "MEDIA_PONDERADA",
        "NENHUMA",
        "PELA_SOMA_DOS_PESOS",
        "MEIO_PARA_CIMA",
        "MAIOR_PONTUACAO_NA_ETAPA",
        "MAIOR_VALOR_DE_FATO",
        "MENOR_VALOR_DE_FATO",
        "ULTIMO_NO_CRITERIO",
        "CRITERIO_NAO_SE_APLICA",
    ):
        assert enumeracao not in escrito, enumeracao


def test_nenhuma_linha_da_classificacao_ultrapassa_a_margem():
    """FR-029, no recuo onde este trabalho é mais capaz de quebrá-lo.

    O par rótulo-valor escreve o valor a partir da largura do rótulo, e aqui ele começa 32 pontos
    para dentro — mais fundo que os pares da Etapa, e com um valor que pode enumerar Etapas até
    encher a linha. Um rótulo longo empurrando um valor longo é exatamente o caso em que o refluxo
    passaria da margem sem nenhum teste existente notar.
    """
    from processo_seletivo.publicacoes.infrastructure.pdf import (
        LARGURA,
        MARGEM,
        METRICA_DO_EDITAL,
    )

    # O Edital mede pela fonte que embute (069, FR-1381); a Helvetica é a do comprovante.
    largura = METRICA_DO_EDITAL.largura
    from tests.unit.publicacoes.test_pdf import linhas_desenhadas

    muitas = [
        {**ETAPAS[0], "id": f"{indice:08d}-0000-0000-0000-000000000000", "name": f"Etapa {indice}"}
        for indice in range(1, 13)
    ]
    conteudo = com_classificacao(
        etapas=muitas, marcos=[marco(stages=[etapa["id"] for etapa in muitas])]
    )

    util = LARGURA - 2 * MARGEM
    for linha, fonte, tamanho, recuo in linhas_desenhadas(documento(conteudo)):
        assert largura(linha, tamanho, fonte) + recuo <= util + 0.5, f"{linha!r} passa da margem"


def test_com_mais_de_um_perfil_o_bloco_diz_de_qual_perfil_e_o_marco():
    """Dois Perfis publicam marcos homônimos, e a regra de um não é a do outro.

    O bloco deixou de ser tabela e perdeu a legenda que o nomeava; o Perfil volta ao título por
    isso — o documento não pode ter dois "Marcos classificatórios" indistinguíveis quando a
    Etapa que cada um combina, e o peso com que a combina, são outros.
    """
    base = snapshot()["profiles"][0]
    segundo = {
        **base,
        "id": "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee",
        "code": "DOC-MAT",
        "name": "Professor de Matemática",
        "declaredFacts": [],
        "classificationMilestones": [marco(stages=[TITULOS])],
    }
    primeiro = {**base, "declaredFacts": FATOS, "classificationMilestones": [marco()]}

    escrito = texto(snapshot(profiles=[primeiro, segundo], stages=ETAPAS))

    assert "Regras de classificação — DOC-INFO" in escrito
    assert "Regras de classificação — DOC-MAT" in escrito
    assert "A nota final é a pontuação obtida na Etapa “Análise de títulos”." in escrito


# ---------------------------------------------------------------------------
# 032 — a seção do marco diz como a ordem nasce, e publica o método do sorteio
# ---------------------------------------------------------------------------
#
# **O `ACH-50`, visto do papel.** O documento de um Edital de sorteio imprimia "soma ponderada da
# Etapa…" — uma regra que aquele marco não aplica — e não imprimia nada do método que ele aplica.
# Quem recebia o Edital lia um método falso e não tinha como conferir o sorteio contra a norma.
#
# **O documento publica a norma, e não o resultado.** Ele imprime a ocorrência que **fixará** a
# semente, e nunca a semente: no dia da publicação ela ainda não existe. Quem publica a semente é o
# documento do resultado do sorteio (`Algoritmo`, `Semente`), e a verificação pública compara os
# dois — é essa comparação que a `FR-465` torna possível.

# **As três declarações de `occurrence` deste arquivo diziam `concurso 6100 da Loteria Federal`**, e
# a `035` as corrigiu — as **fixtures**, e nunca a regra (FR-512, `research.md` R-6).
#
# Elas não eram um obstáculo à feature: eram a evidência dela. Alguém do próprio projeto, escrevendo
# uma fixture, escreveu a referência do jeito que uma pessoa escreve — com o número no meio e a
# fonte repetida no fim, embora a fonte já seja o campo de cima — e o motor não a derivaria. O
# número estava lá; ele só não estava onde a regra o procura.
#
# **Afrouxar a derivação para achar o número em qualquer posição** resolveria estas três linhas e
# criaria ambiguidade onde há mais de um número: `concurso 6100 de 2026` derivaria para **2027**.
METODO_DO_EDITAL = {
    "algorithm": "IFES-SORTEIO-SHA256-v1",
    "source": "Loteria Federal",
    "occurrence": "Concurso 6100",
    "occurrenceAt": "2026-11-20T20:00:00-03:00",
    "derivation": "o primeiro concurso realizado após a data programada do sorteio",
    "normalization": {
        "rule": "DIGITOS_EM_SEQUENCIA",
        "text": "os dígitos das cinco dezenas, em sequência",
    },
    "substitutionRule": {
        "rule": "OCORRENCIA_SEGUINTE_DA_MESMA_FONTE",
        "text": "a ocorrência seguinte da mesma fonte",
    },
}

METODO_PROPRIO = {
    **METODO_DO_EDITAL,
    "occurrence": "Concurso 6101",
    "derivation": "o segundo concurso realizado após a data programada do sorteio",
}


def sorteado(**alteracoes):
    """O marco que ordena por sorteio. Sem `stages`: sortear não exige Etapa (030, `FR-432`)."""
    return marco(
        **{
            "code": "SORT-X",
            "name": "Sorteio público",
            "orderProduction": "POR_SORTEIO",
            "stages": [],
            "tiebreakers": [],
            **alteracoes,
        }
    )


def documento_de_sorteio(*, no_marco=None, no_edital=None):
    """O conteúdo de um Edital cujo único marco sorteia, com o método onde o chamador o puser."""
    base = com_classificacao(marcos=[sorteado(drawMethod=no_marco)] if no_marco else [sorteado()])
    if no_marco is None:
        base["profiles"][0]["classificationMilestones"][0].pop("drawMethod", None)
    if no_edital is not None:
        base["drawMethod"] = no_edital
    return texto(base)


def test_o_marco_declara_como_a_ordem_dele_e_produzida():
    """`FR-464`: a primeira coisa que a seção do marco diz é de onde a ordem vem."""
    assert "A ordem de classificação segue a nota final." in texto(com_classificacao())
    # Sob sorteio, a forma é dita pelo bloco do sorteio e por quem participa dele (C2, C4).
    sorteio = documento_de_sorteio(no_edital=METODO_DO_EDITAL)
    assert "Sorteio A ordem será definida a partir do resultado de" in sorteio
    assert "Participam do sorteio todas as inscrições enviadas." in sorteio


def test_o_marco_do_acervo_sem_forma_declarada_sai_exatamente_como_hoje():
    """A outra metade da `FR-464`, e a que protege o acervo.

    Marco composto antes da `030` não declara `orderProduction`, e a ausência **é** a afirmação:
    dela os leitores derivam o comportamento de sempre. O documento dele não ganha o par `Ordem`, e
    tudo o mais continua onde estava — inclusive a combinação, que é o que ele sempre imprimiu.
    """
    do_acervo = marco()
    do_acervo.pop("orderProduction")

    escrito = texto(com_classificacao(marcos=[do_acervo]))

    assert "A ordem de classificação segue a nota final." not in escrito
    assert (
        "A nota final é a soma das pontuações nas Etapas “Prova didática” (peso 2) e “Análise de "
        "títulos” (peso 1)" in escrito
    )


@pytest.mark.parametrize(
    ("rotulo", "trecho"),
    [
        ("Algoritmo", "algoritmo IFES-SORTEIO-SHA256-v1."),
        ("Fonte", "da fonte “Loteria Federal”"),
        ("Ocorrência", "do resultado de “Concurso 6100”"),
        ("Quando", "de 20/11/2026, às 20h."),
        ("Derivação", "Qual concurso: o primeiro concurso realizado após a data programada"),
        ("Semente", "Semente: o número usado no sorteio: os dígitos das cinco dezenas"),
        ("Se faltar", "Se faltar: a ocorrência seguinte da mesma fonte"),
    ],
)
def test_o_documento_imprime_os_sete_dados_do_metodo(rotulo, trecho):
    """`FR-465` e `SC-158`: os sete que tornam a semente reproduzível por terceiro.

    O instante sai como um Edital escreve data e hora — `20/11/2026, às 20h` —, e não como um banco
    a armazena. A normalização e a substituição saem pela **frase publicada**: o identificador é o
    que a máquina aplica, e ele mora no manifesto do sorteio, não no Edital.
    """
    escrito = documento_de_sorteio(no_edital=METODO_DO_EDITAL)

    assert trecho in escrito, rotulo


def test_os_campos_do_metodo_saem_todos_do_vocabulario_do_dominio():
    """Cada um dos sete campos do método tem o seu valor no papel (FR-465, FR-1376).

    A varredura é sobre a **fonte**, e não sobre a grafia: se `CAMPOS_DO_METODO` ganhar um oitavo
    campo, ou perder um, este teste falha antes de o documento passar a omitir algo que a norma
    declara. Desde a `069` a redação diz os campos em frases (a fonte e a ocorrência na abertura),
    e por isso a varredura é pelo valor de cada campo, e não pelo rótulo.
    """
    from processo_seletivo.editais.domain.perfis import CAMPOS_DO_METODO
    from processo_seletivo.publicacoes.infrastructure.pdf import _valor_do_campo_do_metodo

    escrito = documento_de_sorteio(no_edital=METODO_DO_EDITAL)

    assert len(CAMPOS_DO_METODO) == 7
    for campo, rotulo in CAMPOS_DO_METODO:
        assert _valor_do_campo_do_metodo(campo, METODO_DO_EDITAL) in escrito, rotulo


@pytest.mark.parametrize(
    ("no_marco", "no_edital", "grafia"),
    [
        (None, METODO_DO_EDITAL, "Método: comum a este Edital"),
        (
            METODO_PROPRIO,
            METODO_DO_EDITAL,
            "Método: próprio deste sorteio, diferente do comum deste Edital",
        ),
        (METODO_PROPRIO, None, "Método: próprio deste sorteio"),
    ],
)
def test_o_documento_diz_qual_metodo_governa_o_marco(no_marco, no_edital, grafia):
    """`FR-466`, e são três grafias — a quarta não chega ao documento porque `FR-467` a recusa."""
    assert grafia in documento_de_sorteio(no_marco=no_marco, no_edital=no_edital)


def test_o_proprio_identico_ao_comum_nao_e_anunciado_como_divergente():
    """A `FR-466` nomeia a divergência **quando ela existe**.

    Um marco que declara o próprio idêntico ao comum não diverge de nada, e escrever que diverge
    seria o documento afirmando uma diferença que ninguém publicou.
    """
    escrito = documento_de_sorteio(no_marco=METODO_DO_EDITAL, no_edital=METODO_DO_EDITAL)

    assert "Método: próprio deste sorteio" in escrito
    assert "diferente do comum" not in escrito
    assert "diverge" not in escrito


def test_o_marco_que_sorteia_nao_imprime_combinacao_de_pontuacoes():
    """`FR-468`: aquela ordem não vem de nota, e imprimi-la era o que afirmava um método falso."""
    escrito = documento_de_sorteio(no_edital=METODO_DO_EDITAL)

    assert "Combinação" not in escrito
    assert "Normalização:" not in escrito
    assert "soma ponderada" not in escrito
    assert "A nota final" not in escrito


def test_o_marco_que_ordena_por_pontuacao_nao_ganha_bloco_de_sorteio():
    """A contraprova simétrica: o Edital comum não passa a falar de sorteio."""
    escrito = texto(com_classificacao())

    assert "Sorteio" not in escrito
    assert "Método:" not in escrito
    assert "nas Etapas “Prova didática” (peso 2)" in escrito


# ---------------------------------------------------------------------------
# A divergência anunciada tem de existir — contra a representação que a tela produz
# ---------------------------------------------------------------------------
#
# **O caso que os testes acima não alcançavam**, e que uma revisão encontrou: eles montam os dois
# métodos à mão, com a mesma forma, e por isso a igualdade bruta os satisfazia. A tela produz outra
# coisa — o método do **marco** carrega `qualifyingStageId`, que é dele, e o método **comum** não o
# carrega, porque qual Etapa habilita depende de quais Etapas aquele marco enumera.
#
# Resultado: dois métodos campo a campo idênticos diferiam por uma chave nula, e o documento
# anunciava *"diverge do comum deste Edital"* sobre um marco que publica exatamente o método comum.
# Num documento normativo e imutável, essa afirmação não tem conserto.
#
# Por isso este bloco **não monta os dicionários**: ele os pede a `interface/forms.py`, a partir do
# mesmo formulário. É o que amarra o documento à representação real.

CAMPOS_DO_FORMULARIO = {
    "algorithm": "IFES-SORTEIO-SHA256-v1",
    "source": "Loteria Federal",
    "occurrence": "Concurso 6100",
    "occurrenceAt": "2026-11-20T20:00:00-03:00",
    "derivation": "o primeiro concurso realizado após a data programada do sorteio",
    "normalizationRule": "DIGITOS_EM_SEQUENCIA",
    "normalizationText": "os dígitos das cinco dezenas, em sequência",
    "substitutionRule": "OCORRENCIA_SEGUINTE_DA_MESMA_FONTE",
    "substitutionText": "a ocorrência seguinte da mesma fonte",
}


def _metodos_como_a_tela_os_produz(**divergencia):
    """`(próprio, comum)` lidos de `interface/forms.py`, a partir do mesmo formulário.

    `divergencia` altera um campo **do marco**, para o caso em que a divergência é real.
    """
    from processo_seletivo.interface import forms

    do_edital = {f"edital-draw-{campo}": valor for campo, valor in CAMPOS_DO_FORMULARIO.items()}
    do_marco = {
        f"m-draw-{campo}": divergencia.get(campo, valor)
        for campo, valor in CAMPOS_DO_FORMULARIO.items()
    }
    return forms._metodo_de_sorteio(do_marco, "m"), forms.metodo_comum_do_formulario(do_edital)


def test_a_tela_produz_um_proprio_que_difere_do_comum_por_uma_chave_nula():
    """A premissa, e é ela que faltava: sem isto o teste abaixo provaria outra coisa.

    Se um dia o formulário parar de gravar a chave, ou o método comum passar a carregá-la, este
    caso falha e diz que a premissa mudou — em vez de o teste seguinte passar a não exercitar nada.
    """
    proprio, comum = _metodos_como_a_tela_os_produz()

    assert proprio != comum, "a igualdade bruta acha diferença…"
    assert set(proprio) - set(comum) == {"qualifyingStageId"}
    assert proprio["qualifyingStageId"] is None, "…e ela é uma chave nula, e não uma norma"


def test_o_metodo_do_marco_igual_ao_comum_nao_e_anunciado_como_divergente():
    """`FR-466`: o documento não afirma uma divergência que ele mesmo não mostra."""
    proprio, comum = _metodos_como_a_tela_os_produz()

    escrito = documento_de_sorteio(no_marco=proprio, no_edital=comum)

    assert "Método: próprio deste sorteio" in escrito
    assert "diferente do comum" not in escrito


def test_a_divergencia_real_continua_sendo_nomeada():
    """A contraprova, e a que uma normalização larga demais apagaria.

    Trocado um dos sete campos impressos, a divergência **existe** e o documento a nomeia — que é o
    que dá ao leitor a razão de conferir este bloco, e não o método comum do Edital.
    """
    proprio, comum = _metodos_como_a_tela_os_produz(occurrence="Concurso 6101")

    escrito = documento_de_sorteio(no_marco=proprio, no_edital=comum)

    assert "Método: próprio deste sorteio, diferente do comum deste Edital" in escrito


def test_a_etapa_de_habilitacao_declarada_nao_cria_divergencia_sozinha():
    """A Etapa de habilitação é do marco, e o método comum **nunca** a carrega.

    Ela não pode, por isso, ser fonte de divergência: um marco que a declara está **especificando**
    o que o comum não tem como dizer, e não contrariando-o. O documento passou a imprimi-la, fora
    dos sete (abaixo), e ela continua fora da comparação.
    """
    proprio, comum = _metodos_como_a_tela_os_produz()
    proprio = {**proprio, "qualifyingStageId": DIDATICA}

    escrito = documento_de_sorteio(no_marco=proprio, no_edital=comum)

    assert "Método: próprio deste sorteio" in escrito
    assert "diferente do comum" not in escrito
    assert (
        "Participam do sorteio só as inscrições habilitadas na Etapa “Prova didática”." in escrito
    )


# ---------------------------------------------------------------------------
# O documento dizia parte do corte e calava quem entra no sorteio (achado de 27/09/2026)
# ---------------------------------------------------------------------------
#
# **A `FR-185` da `014` pede a Regra de Corte no documento, e ela tem seis campos.** O documento
# imprimia quatro: faltavam o desfecho do empate na última posição e a continuação — os dois que
# mudam quem continua no certame. E o sorteio publicava o método sem dizer sobre quem ele corre: a
# Etapa que habilita a participar dele. A Revisão lê estas mesmas frases (`interface/revisao.py`).


def cortado(**regra):
    return marco(
        cutRule={
            "targetKind": "FIXED",
            "targetCount": 10,
            "surplusCount": 0,
            "governedStage": "NONE",
            **regra,
        }
    )


@pytest.mark.parametrize(
    ("desfecho", "frase"),
    [
        (
            "ADMITS_SURPLUS",
            "Se houver empate na última das 10 (dez) posições de cada lista de concorrência, "
            "passam todas as pessoas empatadas, mesmo que ultrapassem esse total.",
        ),
        (
            "STRICT",
            "Se houver empate na última das 10 (dez) posições de cada lista de concorrência, "
            "esse total não é ultrapassado: quem passa só é definido depois de resolvido o empate.",
        ),
    ],
)
def test_o_documento_imprime_o_desfecho_do_empate_no_corte(desfecho, frase):
    """`FR-181` declara, `FR-185` publica: com alvo 10 e três empatados na 10ª, um leva doze."""
    escrito = texto(com_classificacao(marcos=[cortado(tieOutcome=desfecho, continuation="NONE")]))

    # 133 (FR-4553): com reservada no Perfil, o alvo fixo diz "de cada lista de concorrência".
    assert (
        "Seguem no processo as 10 (dez) primeiras pessoas classificadas de cada lista de "
        "concorrência." in escrito
    )
    assert frase in escrito


@pytest.mark.parametrize(
    ("continuacao", "frase"),
    [
        (
            "ALLOWED",
            "Depois, poderão ser chamadas outras pessoas, além dessas, seguindo a mesma ordem.",
        ),
        ("NONE", "Não serão chamadas pessoas além dessas."),
    ],
)
def test_o_documento_imprime_a_continuacao_do_corte(continuacao, frase):
    """`FR-226` declara, `FR-185` publica — e depois de publicada ela nem por Retificação muda."""
    escrito = texto(
        com_classificacao(marcos=[cortado(tieOutcome="STRICT", continuation=continuacao)])
    )

    assert frase in escrito


def test_o_empate_e_a_continuacao_seguem_o_corte_e_so_ele():
    """ "Essa quantidade" é a do corte: sem a frase do corte, as duas não têm a que se referir."""
    sem_corte = texto(com_classificacao())
    sem_alvo = texto(com_classificacao(marcos=[cortado(targetCount=None, tieOutcome="STRICT")]))

    for escrito in (sem_corte, sem_alvo):
        assert "Se houver empate" not in escrito
        assert "além desses" not in escrito


def test_o_alvo_de_um_concorda_com_o_numero():
    """ "Progridem os 1 (um) primeiros" saía do alvo fixo de um."""
    um = texto(com_classificacao(marcos=[cortado(targetCount=1, tieOutcome="STRICT")]))
    com_suplente = texto(
        com_classificacao(marcos=[cortado(targetCount=1, surplusCount=1, tieOutcome="STRICT")])
    )

    assert (
        "Segue no processo a 1 (uma) primeira pessoa classificada de cada lista de concorrência."
        in um
    )
    assert (
        "Seguem no processo a 1 (uma) primeira pessoa classificada de cada lista de concorrência, "
        "mais "
        "1 (uma) pessoa suplente."
    ) in com_suplente


def test_o_sorteio_sem_etapa_de_habilitacao_diz_que_todas_participam():
    """A ausência é norma — entram todas as submetidas (021, R-012) —, e o documento a diz."""
    comum = documento_de_sorteio(no_edital=METODO_DO_EDITAL)
    proprio = documento_de_sorteio(no_marco={**METODO_PROPRIO, "qualifyingStageId": None})

    for escrito in (comum, proprio):
        assert "Participam do sorteio todas as inscrições enviadas." in escrito


def test_a_habilitacao_fica_no_bloco_do_sorteio_e_nao_no_marco_de_pontuacao():
    assert "Participam do sorteio" not in texto(com_classificacao())
