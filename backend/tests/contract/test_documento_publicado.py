"""Os bytes do documento publicado, congelados antes de o renderizador ganhar um modo.

Esta fixture prova **uma** coisa: que a introdução do modo de prévia não alterou o documento
oficial. Ela não descreve o conteúdo do PDF — para isso existe `tests/unit/publicacoes/test_pdf.py`,
que afirma o que precisa aparecer. Aqui o que se afirma é a ausência de mudança, e por isso a
comparação é byte a byte: qualquer coisa que altere a composição do documento publicado faz este
teste falhar, inclusive uma alteração que os testes de conteúdo não notariam.

**Regenerar a fixture só é legítimo na mesma tarefa que mudar a composição de propósito**, com o
diff revisado. Regenerá-la para fazer um teste passar é apagar a única evidência que ela guarda.

O snapshot fica versionado ao lado dos bytes: sem ele a fixture seria um arquivo binário que
ninguém consegue reproduzir, e a comparação viraria fé.

**O snapshot é um Edital na versão canônica vigente, e isso é requisito da fixture.** Ele nasceu na
versão 3 e ali ficou enquanto o esquema andava até a 7 — de modo que a comparação byte a byte
cobria um Edital que o sistema já não emite, e nenhuma composição posterior à `009` passava por
aqui. A elevação foi autoral onde a `elevacao.py` recusa converter (o degrau 4, que traz
`documentRequirements`, porque dizer que um Edital não exige documento algum é dizer alguma coisa)
e mecânica onde ela converte, escrevendo a mesma grafia da ausência que aquele módulo escreve.
Quem acrescentar um degrau ao esquema tem de trazer a fixture junto: uma fixture em versão vencida
não afirma ausência de mudança — afirma ausência de cobertura.

**Duas naturezas, tratadas de forma oposta (`008`, D-010).**

*Invariante* — o que a `008` não pode quebrar:
`test_o_modo_publicado_explicito_e_o_mesmo_do_padrao`,
`test_a_previa_nao_carrega_nenhuma_afirmacao_de_integridade`,
`test_modo_desconhecido_e_recusado_em_vez_de_cair_no_publicado`,
`test_nenhum_estado_interno_de_entidade_aparece_no_documento`,
`test_nenhum_decimal_canonico_de_quatro_casas_chega_ao_documento`,
`test_a_forma_canonica_do_snapshot_nao_e_tocada_pela_apresentacao`,
`test_as_regras_de_apresentacao_valem_tambem_na_previa`.

*Forma da apresentação* — atualizados junto da entrega que os torna falsos:
`test_o_documento_publicado_continua_byte_a_byte_o_mesmo` (a fixture é regenerada a cada entrega
que muda a composição de propósito, FR-044), `test_percentual_peso_e_nota_saem_em_portugues` e
`test_decimal_com_parte_fracionaria_usa_virgula` (os valores continuam obrigatórios; a frase que
os cerca muda na entrega 3).
"""

import json
import re
from datetime import date
from pathlib import Path

import pytest

from processo_seletivo.publicacoes.domain.vocabulario_da_regra import REDACAO_2, REDACAO_3
from processo_seletivo.publicacoes.infrastructure.pdf import (
    MARCA_DE_PREVIA,
    MODO_PREVIA,
    MODO_PUBLICADO,
    AutoridadeSignataria,
    UnidadeDoAto,
    render_edital_pdf,
)
from processo_seletivo.shared.canonical import canonical_sha256

FIXTURES = Path(__file__).resolve().parent / "fixtures"
SNAPSHOT = json.loads((FIXTURES / "snapshot_publicado.json").read_text(encoding="utf-8"))
# A `v2` é a da `178`: o mesmo documento, em PDF/A-2u (FR-8150). A `v1` fica como evidência, e
# `tests/unit/publicacoes/test_documento_da_auditoria_depois_da_178.py` prova que, entre as duas,
# só o arquivo mudou — nenhuma página (FR-8159).
DOCUMENTO = (FIXTURES / "documento_publicado_v2.pdf").read_bytes()

# O hash do próprio snapshot, e não uma constante arbitrária: é o que o ato de publicação passa
# ao renderizador, e é o que aparece na declaração de integridade do documento.
HASH = canonical_sha256(SNAPSHOT)

# A autoridade fixa da fixture, versionada ao lado do snapshot: sem ela a comparação de bytes não
# seria reproduzível por quem não participou da mudança (`008`, FR-044).
AUTORIDADE = AutoridadeSignataria(
    **json.loads((FIXTURES / "autoridade_publicada.json").read_text(encoding="utf-8"))
)


# A data do ato, pela mesma razão (054, FR-990): é contexto do ato, obrigatório no publicado.
DATA_DO_ATO = date.fromisoformat(
    json.loads((FIXTURES / "contexto_publicado.json").read_text(encoding="utf-8"))["data_do_ato"]
)
# A unidade do ato, desde a `060` (FR-1112, FR-1113): o cabeçalho e o local que eram as constantes
# `ORGAO` e `LOCAL`. Versionada ao lado, e **o PDF de referência não foi refeito**: é o que prova a
# FR-1114 — compor a partir da Unidade do Cefor produz os mesmos bytes que as constantes produziam.
_UNIDADE = json.loads((FIXTURES / "unidade_publicada.json").read_text(encoding="utf-8"))
UNIDADE = UnidadeDoAto(cabecalho=tuple(_UNIDADE["cabecalho"]), local=_UNIDADE["local"])


def documento(conteudo, content_hash=HASH, *, modo=MODO_PUBLICADO, **kwargs):
    """Compõe como a publicação compõe — em modo publicado, com a autoridade e a data da fixture.

    Na prévia, a mesma autoridade é a prevista (096, D-012): é a vigente da unidade, que a tela da
    prévia passa para o compositor medir o fecho, e não para imprimi-lo.
    """
    kwargs.setdefault("unidade", UNIDADE)
    # A redação com que a fixture foi publicada: a 2. A 3 (2026-11-13) muda frases, e o contrato é
    # que o documento publicado continue se compondo byte a byte com a redação dele.
    kwargs.setdefault("redacao", REDACAO_2)
    if modo == MODO_PUBLICADO:
        kwargs.setdefault("autoridade", AUTORIDADE)
        kwargs.setdefault("data_do_ato", DATA_DO_ATO)
    else:
        kwargs.setdefault("fechos_previstos", (AUTORIDADE,))
    return render_edital_pdf(conteudo, content_hash, modo=modo, **kwargs)


PAGINA = re.compile(rb"/Type /Page /Parent")
TEXTO_PDF = re.compile(rb"\((.*?)\) Tj", re.DOTALL)
# Só os fluxos de conteúdo das páginas. Desde que o documento embute o brasão, varrer o arquivo
# inteiro alcançaria os bytes da imagem — que não são texto e não decodificam como tal.
CONTEUDO_DA_PAGINA = re.compile(rb"<< /Length \d+ >>\nstream\n(.*?)\nendstream", re.DOTALL)


def conteudo_das_paginas(pdf: bytes) -> bytes:
    return b"\n".join(CONTEUDO_DA_PAGINA.findall(pdf))


def texto_de(pdf: bytes) -> str:
    return "\n".join(
        parte.replace(b"\\(", b"(").replace(b"\\)", b")").decode("cp1252")
        for parte in TEXTO_PDF.findall(conteudo_das_paginas(pdf))
    )


def paginas_de(pdf: bytes) -> list[list[str]]:
    """O texto de cada página, na ordem — que é onde a paginação fica observável.

    Comparar o documento inteiro como uma cadeia só não enxerga quebra: dois documentos com o
    mesmo texto distribuído em páginas diferentes seriam indistinguíveis. A `008` precisa afirmar
    exatamente essa distribuição (FR-042), e por isso a extração é por fluxo de página.
    """
    return [
        [
            parte.replace(b"\\(", b"(").replace(b"\\)", b")").decode("cp1252")
            for parte in TEXTO_PDF.findall(fluxo)
        ]
        for fluxo in CONTEUDO_DA_PAGINA.findall(pdf)
    ]


# O que legitimamente distingue os dois modos. Tudo o mais tem de ser igual — é isso que FR-041
# promete, e é a diferença entre "a prévia mostra o que será publicado" e "a prévia mostra outra
# coisa parecida". Cresce com a `008`: a autoridade signatária entra aqui na entrega 5.
RODAPE_DE_IDENTIFICACAO = re.compile(r"^Edital \d+/\d{4}( · |$)")


def corpo_normativo(pagina: list[str], marca_de_previa: str) -> list[str]:
    fora = False
    corpo = []
    for linha in pagina:
        # O fechamento do ato começa no local e data (054, FR-989) e segue pela autoridade
        # signatária: dali em diante é metadado do ato, que só o publicado tem. Antes dele, os dois
        # modos têm de coincidir linha a linha. Na prévia, o lugar dele começa pelo aviso de que o
        # fecho sai na publicação (096, D-012).
        if linha == AUTORIDADE.nome or linha.startswith(
            (
                "Vitória (ES), ",
                "Autoridade responsável pelo ato",
                "Verificação de integridade",
                "Fecho do ato: ",
            )
        ):
            fora = True
        # O rodapé passou a duas âncoras — identificação à esquerda, página à direita —, e as
        # duas são metadado de página, não corpo. A identificação reconhecida pela forma, e não
        # pelo "Edital 0" da fixture: os cenários da auditoria (068) são os Editais 91 e 92.
        if (
            marca_de_previa in linha
            or RODAPE_DE_IDENTIFICACAO.match(linha)
            or linha.startswith(("PRÉVIA —", "Página "))
        ):
            continue
        if not fora:
            corpo.append(linha)
    return corpo


@pytest.mark.contract
def test_o_documento_publicado_continua_byte_a_byte_o_mesmo():
    assert documento(SNAPSHOT, HASH) == DOCUMENTO


@pytest.mark.contract
def test_o_documento_da_redacao_3_continua_byte_a_byte_o_mesmo():
    """227, SC-6503. Gravado pelo compositor de antes da redação 4, com os dois desfechos do empate
    e com suplentes, que é o que ela muda."""
    conteudo = json.loads((FIXTURES / "conteudo_da_redacao_3.json").read_text(encoding="utf-8"))
    antes = (FIXTURES / "documento_da_redacao_3.pdf").read_bytes()

    assert documento(conteudo, canonical_sha256(conteudo), redacao=REDACAO_3) == antes


@pytest.mark.contract
def test_o_modo_publicado_explicito_e_o_mesmo_do_padrao():
    """Nomear o modo não pode mudar o documento oficial."""
    assert documento(SNAPSHOT, HASH, modo=MODO_PUBLICADO) == DOCUMENTO


@pytest.mark.contract
def test_a_previa_nao_carrega_nenhuma_afirmacao_de_integridade():
    """FR-014: o que não pode sair de uma prévia é a afirmação, não o desenho.

    O hash é passado vazio pela view, mas o teste passa o hash **de verdade** justamente para
    provar que o modo o ignora: se a garantia dependesse de o chamador lembrar de esvaziá-lo, ela
    estaria com quem não a tem.
    """
    texto = texto_de(documento(SNAPSHOT, HASH, modo=MODO_PREVIA))

    assert HASH not in texto
    assert HASH[:16] not in texto
    assert "INTEGRIDADE" not in texto
    assert "deriva integralmente da versão homologada" not in texto
    assert "SHA-256" not in texto


@pytest.mark.contract
def test_a_previa_se_identifica_em_todas_as_paginas():
    muitos = {
        **SNAPSHOT,
        "profiles": [
            {**SNAPSHOT["profiles"][0], "code": f"P{indice:02d}", "id": str(indice)}
            for indice in range(1, 26)
        ],
    }
    pdf = documento(muitos, HASH, modo=MODO_PREVIA)
    paginas = len(PAGINA.findall(pdf))
    assert paginas >= 3, paginas

    texto = texto_de(pdf)
    assert texto.count(MARCA_DE_PREVIA) >= paginas, "a marca precisa estar em todas as páginas"


@pytest.mark.contract
def test_a_previa_traz_o_mesmo_conteudo_normativo_do_publicado():
    """FR-013: o que muda é a moldura, não o Edital."""
    publicado = texto_de(documento(SNAPSHOT, HASH))
    previa = texto_de(documento(SNAPSHOT, HASH, modo=MODO_PREVIA))

    # `20%`, e não `20.0000`: a forma canônica continua com quatro casas no snapshot, mas o
    # documento escreve em português nos dois modos — legibilidade não é privilégio do publicado.
    for esperado in ("DOC-INFO", "Professor de Informática", "PPP", "Lei 12.990/2014", "20%"):
        assert esperado in publicado and esperado in previa, esperado


@pytest.mark.contract
def test_modo_desconhecido_e_recusado_em_vez_de_cair_no_publicado():
    """Errar o nome do modo não pode produzir, em silêncio, um documento com cara de publicado."""
    with pytest.raises(ValueError):
        render_edital_pdf(SNAPSHOT, HASH, modo="PREVIEW_", unidade=UNIDADE)


# ---------------------------------------------------------------------------
# 007 — O documento se lê como um Edital (FR-002, FR-003)
# ---------------------------------------------------------------------------


@pytest.mark.contract
def test_nenhum_estado_interno_de_entidade_aparece_no_documento():
    """FR-002: o estado do Evento descreve a gestão do certame, não o Edital.

    A fixture tem dois Eventos, ambos `PLANEJADO`. Um Edital publicado anuncia suas inscrições;
    não informa ao candidato que elas estão "planejadas".
    """
    texto = texto_de(documento(SNAPSHOT, HASH))

    for estado in ("PLANEJADO", "EM_ANDAMENTO", "CONCLUIDO", "CANCELADO"):
        assert estado not in texto, estado
    assert "Situação:" not in texto


@pytest.mark.contract
def test_nenhum_decimal_canonico_de_quatro_casas_chega_ao_documento():
    """FR-003: a forma de quatro casas é do snapshot, não do papel."""
    texto = texto_de(documento(SNAPSHOT, HASH))

    assert not re.search(r"\d\.\d{4}\b", texto), "decimal canônico vazou para o documento"


@pytest.mark.contract
def test_percentual_peso_e_nota_saem_em_portugues():
    """A fixture carrega percentual 20.0000, peso 2.0000 e nota mínima 7.0000."""
    texto = texto_de(documento(SNAPSHOT, HASH))

    # **Forma atualizada pela `008`/US2**: o percentual saiu da frase corrida e virou célula. O
    # valor continua obrigatório, e continua em português — que é o que este teste guarda.
    # **Forma atualizada pela `008`/US2 e US3**: percentual virou célula da tabela de modalidades,
    # peso e nota mínima viraram pares rótulo-valor da Etapa. Os valores continuam obrigatórios e
    # continuam em português — que é o que este teste guarda.
    assert "20%" in texto
    # **Forma atualizada pela `069`** (E2): os pares viraram frase, com os mesmos valores.
    assert "nota mínima de 7" in texto and "peso 2" in texto


@pytest.mark.contract
def test_decimal_com_parte_fracionaria_usa_virgula():
    """Zeros à direita somem; a casa que informa alguma coisa permanece, com vírgula."""
    fracionario = json.loads(json.dumps(SNAPSHOT))
    regra = fracionario["profiles"][0]["competitionModalities"][0]["normativeRule"]
    regra["percentage"] = "12.5000"
    fracionario["stages"][0]["weight"] = "1.7500"

    texto = texto_de(documento(fracionario, canonical_sha256(fracionario)))

    assert "12,5%" in texto
    assert "1,75" in texto


@pytest.mark.contract
def test_a_forma_canonica_do_snapshot_nao_e_tocada_pela_apresentacao():
    """FR-001: o compositor lê o snapshot; não o reescreve.

    A garantia que sustenta o hash: renderizar não pode ter efeito colateral sobre o conteúdo.
    """
    antes = json.dumps(SNAPSHOT, sort_keys=True)
    documento(SNAPSHOT, HASH)
    assert json.dumps(SNAPSHOT, sort_keys=True) == antes
    assert SNAPSHOT["stages"][0]["weight"] == "2.0000"


@pytest.mark.contract
def test_as_regras_de_apresentacao_valem_tambem_na_previa():
    """T009: legibilidade não é privilégio do documento publicado."""
    texto = texto_de(documento(SNAPSHOT, HASH, modo=MODO_PREVIA))

    assert "PLANEJADO" not in texto
    assert not re.search(r"\d\.\d{4}\b", texto)
    assert "20%" in texto


def _com_atribuicoes_comuns():
    """O snapshot da fixture com três Perfis, dois de mesmas atribuições (064, FR-1194).

    A fixture tem um Perfil só, e por isso nunca compõe a subseção comum. Sem este segundo caso, a
    igualdade de quebras entre prévia e publicado não seria afirmada sobre o documento que a `064`
    passou a compor.
    """
    perfil = SNAPSHOT["profiles"][0]
    return {
        **SNAPSHOT,
        "profiles": [
            perfil,
            {**perfil, "id": "33333333-3333-3333-3333-000000000064", "code": "DOC-INFO-2"},
            {
                **perfil,
                "id": "33333333-3333-3333-3333-000000000065",
                "code": "DOC-MAT",
                "duties": "Ministrar aulas de Matemática nos cursos técnicos.",
            },
        ],
    }


def _cenario_da_auditoria(nome):
    """O conteúdo congelado de um cenário da auditoria do PDF de 08/10/2026.

    É o documento que a `068` mais muda: tabela de vagas, modalidades e frases uma vez, requisitos
    e marcos em subseções comuns. Sem ele, a igualdade de quebras entre prévia e publicado não seria
    afirmada sobre a seção consolidada (FR-1356).
    """
    import json
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[3]
    caminho = raiz / "doc" / "auditoria-edital-pdf-2026-10-08" / "snapshots" / nome
    return json.loads(caminho.read_text(encoding="utf-8"))["content"]


COM_ATRIBUICOES_COMUNS = _com_atribuicoes_comuns()
CENARIOS_DE_PAGINACAO = [
    pytest.param(SNAPSHOT, id="fixture"),
    pytest.param(COM_ATRIBUICOES_COMUNS, id="atribuicoes-comuns"),
    pytest.param(_cenario_da_auditoria("A-conteudo-publicado.json"), id="consolidado-A"),
    pytest.param(_cenario_da_auditoria("B-conteudo-publicado.json"), id="consolidado-B"),
]


# ---------------------------------------------------------------------------
# 008 — Prévia e publicado são o mesmo documento (FR-041, FR-042)
# ---------------------------------------------------------------------------


@pytest.mark.contract
@pytest.mark.parametrize("conteudo", CENARIOS_DE_PAGINACAO)
def test_o_corpo_normativo_quebra_nas_mesmas_paginas_na_previa_e_no_publicado(conteudo):
    """FR-042: a marca de prévia não pode deslocar o conteúdo.

    Enquanto ela for escrita **dentro** do fluxo, tudo desce — e a prévia passa a quebrar em
    lugares diferentes daqueles em que o documento será publicado. Quem revisa a prévia estaria
    revisando uma paginação que não é a que sai. É o defeito que D-011 corrige tirando a marca do
    fluxo: fora dele, a igualdade é garantida por construção, e não por coincidência de medida.
    """
    resumo = canonical_sha256(conteudo)
    publicado = paginas_de(documento(conteudo, resumo))
    previa = paginas_de(documento(conteudo, resumo, modo=MODO_PREVIA))

    # O publicado pode ter **mais** páginas: o fechamento do ato — autoridade e verificação — só
    # existe nele, e é um bloco coeso que pode não caber na última página do corpo. O que FR-041
    # promete é que o **corpo normativo** quebre igual, e é isso que se compara.
    assert len(publicado) >= len(previa), "o publicado paginou o corpo em menos páginas"
    for numero, uma in enumerate(previa, 1):
        outra = publicado[numero - 1]
        assert corpo_normativo(uma, MARCA_DE_PREVIA) == corpo_normativo(outra, MARCA_DE_PREVIA), (
            f"o corpo normativo da página {numero} difere entre prévia e publicado"
        )
    for excedente in publicado[len(previa) :]:
        assert not corpo_normativo(excedente, MARCA_DE_PREVIA), (
            "a página a mais do publicado deveria conter só o fechamento do ato"
        )


@pytest.mark.contract
@pytest.mark.parametrize("conteudo", CENARIOS_DE_PAGINACAO)
def test_removidas_as_diferencas_permitidas_as_composicoes_sao_equivalentes(conteudo):
    """As diferenças entre os dois modos são as declaradas, e nenhuma outra.

    O teste acima compara página a página; este compara o documento inteiro, e por isso pega o que
    aquele não pegaria: uma linha que só existisse num dos modos sem mudar quebra nenhuma.
    """
    resumo = canonical_sha256(conteudo)
    publicado = [
        linha
        for pagina in paginas_de(documento(conteudo, resumo))
        for linha in corpo_normativo(pagina, MARCA_DE_PREVIA)
    ]
    previa = [
        linha
        for pagina in paginas_de(documento(conteudo, resumo, modo=MODO_PREVIA))
        for linha in corpo_normativo(pagina, MARCA_DE_PREVIA)
    ]

    assert previa == publicado


@pytest.mark.contract
def test_o_cenario_de_atribuicoes_comuns_compoe_mesmo_a_subsecao_comum():
    """064: o segundo cenário de paginação só vale se de fato compuser a subseção comum."""
    texto = "\n".join(
        linha for pagina in paginas_de(documento(COM_ATRIBUICOES_COMUNS)) for linha in pagina
    )
    assert "Atribuições comuns aos Perfis DOC-INFO e DOC-INFO-2" in texto


@pytest.mark.contract
def test_tirar_a_marca_do_fluxo_nao_toca_os_bytes_do_documento_publicado():
    """A marca nunca foi composta no publicado, e movê-la não pode passar a compô-la.

    **Se este teste falhar, a fixture não está velha.** Ele afirma que uma mudança que só deveria
    afetar a prévia não afetou o publicado; regenerar a fixture aqui apagaria exatamente a
    evidência que ele existe para produzir. A leitura correta de uma falha é que a região fixa
    invadiu a geometria do fluxo.
    """
    assert documento(SNAPSHOT, HASH) == DOCUMENTO
    assert MARCA_DE_PREVIA not in texto_de(DOCUMENTO)


# ---------------------------------------------------------------------------
# 015 — A fixture é um Edital que classifica (E2E15-004/005/008)
# ---------------------------------------------------------------------------


@pytest.mark.contract
def test_a_regra_classificatoria_publicada_e_reconstituivel_no_documento():
    """O que a comparação de bytes cobre, dito por extenso — e por que não basta o byte.

    A fixture guarda a ausência de mudança; sozinha, ela é re-baselinável. Uma regeneração
    descuidada trocaria os bytes e continuaria verde, e o documento poderia voltar a imprimir
    "2º maior valor declarado" sem dizer de quê sem que nada aqui reclamasse. Estas afirmações
    são o que sobrevive a uma regeneração: cada parâmetro que fecha a conta, no papel, com os
    nomes publicados.
    """
    texto = texto_de(documento(SNAPSHOT, HASH))

    # **Na redação 2 desde a `069`**: os mesmos parâmetros, ditos na voz do candidato.
    texto = " ".join(texto.split())
    # O alvo de cada tipo de critério, resolvido — e não o enum nem o identificador.
    assert "1º maior pontuação na Etapa “Prova didática”" in texto
    assert (
        "2º maior número de meses de experiência no ensino a distância, informado na inscrição"
        in texto
    )
    assert "3º data de nascimento mais antiga, informada na inscrição" in texto
    # Os fatos que a inscrição vai exigir, anunciados antes dela.
    assert "Na inscrição, informe também:" in texto
    assert "• a data de nascimento" in texto
    # Os parâmetros que fecham a conta, junto da regra que os usa.
    assert (
        "A nota final é a soma das pontuações nas Etapas “Prova didática” (peso 2) e “Análise de "
        "títulos” (peso 1), cada uma multiplicada pelo seu peso." in texto
    )
    assert "arredondada para 2 casas decimais; a partir da metade, arredonda-se para cima" in texto


@pytest.mark.contract
def test_a_elevacao_da_fixture_nao_trouxe_identificador_tecnico_para_o_papel():
    """As coleções da versão 7 entraram carregando `id`, e é por aí que um UUID vazaria."""
    texto = texto_de(documento(SNAPSHOT, HASH))

    assert not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", texto)


@pytest.mark.contract
def test_o_quadro_de_vagas_sai_no_documento_com_a_linha_geral_em_primeiro_lugar():
    """FR-169: a ordem declarada, e a ampla concorrência à frente das reservadas.

    A linha geral vem primeiro **independentemente** da posição dela no array: é apresentação, e é
    o que a D-009 autoriza. O que a ordem declarada governa é a sequência das reservadas entre si.
    """
    partes = texto_de(documento(SNAPSHOT, HASH)).splitlines()
    quadro = partes.index("Tabela 1 — Quadro de vagas")

    assert partes[quadro + 1 : quadro + 3] == ["Lista de concorrência", "Vagas imediatas"]
    assert partes[quadro + 3] == "Ampla concorrência"
    assert "Pessoas pretas, pardas e indígenas (PPP)" in partes[quadro + 3 : quadro + 9]
    assert partes.index("Ampla concorrência") < partes.index(
        "Pessoas pretas, pardas e indígenas (PPP)"
    )
    # O bloco fica **antes** da tabela de Modalidades, dentro da subseção do Perfil.
    assert quadro < partes.index("Tabela 2 — Modalidades de concorrência")


@pytest.mark.contract
def test_a_reversao_declarada_sai_como_frase_abaixo_do_quadro():
    """016, `FR-250`: a regra sobre aquelas quantidades sai junto delas.

    **Abaixo do quadro, e não em bloco próprio**, porque é uma regra sobre aqueles números: lida
    longe deles, quem lê teria de procurar a qual Perfil ela se aplica.

    A frase era a do Edital: o 57/2026 escreve "na hipótese do não preenchimento total", e era isso
    que saía sob `ON_BALANCE`. Desde a `069` sai a redação 2 da mesma regra (V2 do contrato de
    redação): "as vagas reservadas … que não forem preenchidas passam para a ampla concorrência".
    """
    com_reversao = {
        **SNAPSHOT,
        "profiles": [{**SNAPSHOT["profiles"][0], "vacancyReversion": {"kind": "ON_BALANCE"}}],
    }
    partes = texto_de(documento(com_reversao, canonical_sha256(com_reversao))).splitlines()
    quadro = partes.index("Tabela 1 — Quadro de vagas")

    # **A frase é refluida pelo compositor**, e por isso a asserção é sobre a região e não sobre
    # uma linha: o PDF quebra o parágrafo pela largura da página, e prender a quebra faria o teste
    # reprovar no dia em que alguém mudasse a margem.
    regiao = " ".join(partes[quadro:])
    assert "vagas reservadas de um código que não forem preenchidas" in regiao
    assert "passam para a ampla concorrência do mesmo código" in regiao


@pytest.mark.contract
def test_a_reversao_por_esgotamento_sai_com_a_frase_daquele_gatilho():
    """As duas espécies não compartilham frase, porque não dizem a mesma coisa.

    O 28/2026 reverte "havendo ausência de candidatos aprovados"; o 57/2026, "na hipótese do não
    preenchimento total". Publicar a mesma frase para as duas apagaria a diferença que o Edital
    escreveu — e é a diferença que decide se sete vagas mudam de recorte.
    """
    com_reversao = {
        **SNAPSHOT,
        "profiles": [{**SNAPSHOT["profiles"][0], "vacancyReversion": {"kind": "ON_EXHAUSTION"}}],
    }
    texto = texto_de(documento(com_reversao, canonical_sha256(com_reversao)))

    assert "Se não houver candidatos aprovados para as vagas reservadas" in " ".join(texto.split())
    assert "que não forem preenchidas" not in texto


@pytest.mark.contract
def test_o_perfil_sem_reversao_nao_ganha_frase_de_ausencia():
    """**Nem a negação sai.** É a mesma disciplina que a `025` aplicou ao quadro ausente.

    Um Edital que não declarou reversão não passa a afirmar coisa alguma sobre ela: imprimir "não
    há reversão" seria afirmação nova sobre ato já publicado.
    """
    texto = texto_de(documento(SNAPSHOT, HASH))

    assert "ampla concorrência" in texto.lower(), "o quadro continua saindo"
    assert "não preenchimento total" not in texto
    assert "ausência de candidatos aprovados" not in texto
    assert "não reverte" not in texto


@pytest.mark.contract
def test_o_perfil_sem_quadro_omite_a_secao_inteira_sem_frase_de_ausencia():
    """SC-050: nenhum Edital publicado antes desta feature passa a afirmar zero vaga.

    Uma frase do tipo "quadro não declarado" seria uma afirmação nova sobre um documento que não a
    fez. O bloco sai inteiro — título, cabeçalho e legenda —, e nada o substitui.
    """
    sem_quadro = {
        **SNAPSHOT,
        "profiles": [{**SNAPSHOT["profiles"][0], "vacancyTable": []}],
    }
    texto = texto_de(documento(sem_quadro, canonical_sha256(sem_quadro)))

    assert "Quadro de vagas" not in texto
    assert "Lista de concorrência" not in texto
    assert "não declarado" not in texto
    # E o que não é do quadro continua lá: a omissão é do bloco, e não da subseção do Perfil.
    assert "Modalidades de concorrência" in texto
    assert "Vagas imediatas:" in texto, "o total do Perfil continua impresso"


@pytest.mark.contract
def test_a_tabela_comparativa_de_perfis_nao_e_o_quadro_de_vagas():
    """O Princípio I proíbe o mesmo termo nomear dois conceitos (025, R-011, T001).

    `_quadro_de_perfis` tabula **Perfis** — código, localidade, vagas, reserva, carga horária — e o
    quadro de vagas reparte as vagas de um Perfil por lista de concorrência. São coisas diferentes,
    e o documento com um Perfil só imprime apenas a segunda.
    """
    from processo_seletivo.publicacoes.infrastructure import pdf

    assert not hasattr(pdf, "_quadro_de_vagas"), (
        "o nome do domínio pertence ao quadro de vagas, e a função que tabula Perfis é "
        "`_quadro_de_perfis`"
    )
    assert hasattr(pdf, "_quadro_de_perfis")
    assert hasattr(pdf, "_quadro_de_vagas_do_perfil")


@pytest.mark.contract
def test_as_duas_tabelas_de_vagas_nao_se_chamam_a_mesma_coisa():
    """Achado do percurso conduzido: o documento publicava duas "Quadro de vagas" (E2E25-005).

    Com mais de um Perfil, o Edital abre a seção com a tabela comparativa — código, localidade,
    vagas, reserva, carga horária — e depois traz, por Perfil, a repartição das vagas por lista de
    concorrência. As duas saíam com a mesma legenda, dizendo coisas diferentes, e quem lê o Edital
    lê a legenda: renomear a função privada não alcançava isso.
    """
    dois = {
        **SNAPSHOT,
        "profiles": [
            SNAPSHOT["profiles"][0],
            {
                **SNAPSHOT["profiles"][0],
                "id": "22222222-2222-4222-8222-222222222222",
                "code": "P2",
                "name": "Segundo Perfil",
                "competitionModalities": [],
                "vacancyTable": [],
            },
        ],
    }
    texto = texto_de(documento(dois, canonical_sha256(dois)))
    legendas = [linha for linha in texto.splitlines() if linha.startswith("Tabela ")]

    assert any("Perfis de vaga" in legenda for legenda in legendas), (
        "a comparativa diz o que tabula: Perfis"
    )
    # Desde a `068`, com mais de um Perfil, a repartição por lista é uma tabela só para todos os
    # Perfis — "Vagas por lista de concorrência", uma linha por Perfil —, e nenhuma legenda repete
    # outra. O Perfil sem quadro (P2) não tem linha nela.
    titulos = [legenda.split(" — ", 1)[1] for legenda in legendas]
    assert len(titulos) == len(set(titulos)), f"nenhuma legenda repete outra: {legendas}"
    assert "Vagas por lista de concorrência" in titulos
    assert not [titulo for titulo in titulos if titulo.startswith("Quadro de vagas")]
    linhas = [linha.strip() for linha in texto.splitlines() if linha.strip()]
    inicio = next(
        i for i, linha in enumerate(linhas) if linha.endswith("por lista de concorrência")
    )
    fim = next(
        i for i, linha in enumerate(linhas[inicio + 1 :], inicio + 1) if linha.startswith("Tabela ")
    )
    assert "DOC-INFO" in linhas[inicio:fim], "e ela nomeia o Perfil de quem reparte"
    assert "P2" not in linhas[inicio:fim]
