"""Nenhuma superfície da `016` afirma que alguém foi convocado, aceitou ou se matriculou.

A `FR-258` é a proibição, e a `UX-034` é a verificabilidade dela por varredura — as duas provadas
aqui, porque são a mesma frase dita como norma e como método.

**Por que existe.** A fronteira com a `019` é a frase mais fácil de atravessar sem perceber. A
ocupação diz **quantas vagas estão ocupadas**; quem foi chamado, quem aceitou e quem se matriculou
são fatos que esta feature não tem e não pode inventar — ela conta quem está na faixa e habilitado,
e nada mais. Uma legenda escrita com pressa transforma "ocupou" em "foi convocado", e quem lê a tela
lê a palavra, não a spec.

É o irmão simétrico de `test_vocabulario_do_corte.py`: lá a `014` não pode falar de ocupação; aqui a
`016` não pode falar de convocação. As duas varreduras juntas guardam as duas fronteiras do arco.

**Comentário não é afirmação.** Explicar por que uma palavra está proibida exige escrevê-la, e por
isso a varredura lê o texto **sem** comentário e sem docstring — o mesmo critério do precedente.

**A proibição estrutural da `FR-257` não mora aqui.** Varredura de texto prova que a tela não *diz*
que ordenou; não prova que nenhum caminho *ordena*. Isso é prova de import, e está em
`test_dependencia_da_ocupacao.py`.
"""

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"
TEMPLATES = RAIZ / "interface/templates/interface"

# A tela da feature, e os módulos que produzem o que ela e a API dizem.
DA_016 = [
    TEMPLATES / "ocupacao.html",
    # As ações e os registros de cada lista, que saíram da tela para um parcial (277).
    TEMPLATES / "_vagas_da_lista.html",
    TEMPLATES / "ocupacao_historico.html",
    # A conferência da vaga acrescida e o módulo dela (097): a tela é da ocupação, e a fronteira
    # vale para ela inteira — o acréscimo conta vaga, e quem chama para ela é a `019`.
    TEMPLATES / "ocupacao_acrescimo.html",
    RAIZ / "ocupacao/application/acrescimo.py",
    RAIZ / "ocupacao/domain/acrescimo.py",
    RAIZ / "ocupacao/application/emissao.py",
    RAIZ / "ocupacao/application/movimento.py",
    RAIZ / "ocupacao/application/selectors.py",
    RAIZ / "ocupacao/application/causar_faixa.py",
    RAIZ / "ocupacao/domain/apuracao.py",
    RAIZ / "ocupacao/domain/reversao.py",
    # A vaga sem quem a ocupe e a não preenchida (155, FR-6344): a conta, o ato, a conferência e a
    # frase da situação. A pessoa chamada para a vaga é dita assim, e nunca pelo termo da `019`.
    TEMPLATES / "ocupacao_nao_preenchida.html",
    TEMPLATES / "_situacao_da_vaga.html",
    RAIZ / "ocupacao/domain/destinacao.py",
    RAIZ / "ocupacao/application/destinacao.py",
    RAIZ / "interface/destinacao_da_vaga.py",
    RAIZ / "interface/views_da_nao_preenchida.py",
]

# Cada termo com o que ele afirmaria indevidamente. A mensagem entra na falha, para que quem a
# receba entenda a fronteira em vez de só remover a palavra.
PROIBIDOS = {
    r"convoca[çc]": "convocar e comunicar é da 019; esta feature só conta vaga",
    r"convocad": "idem — e o particípio é o mais fácil de escrever sem perceber",
    r"\baceite\b": "aceite é fato da 019, e a ocupação não o conhece",
    r"matr[íi]cul": "matrícula é fato da 019",
    r"desist[êe]nci": "desistência é fato da 019 — e é o que torna metade do 8.8 do 28/2026 "
    "inalcançável hoje",
    r"chamada de suplente": "suplência e chamada são da 019",
}

# **A única exceção, e ela é dita por extenso** (`UX-034` da `016`, emendada em 28/09/2026 pelo
# RC-137). O link que **nomeia a tela vizinha** não afirma que alguém foi convocado: ele leva à
# tela onde isso se decide. Admiti-lo pela palavra abriria a brecha que a varredura existe para
# fechar, e por isso a exceção é o elemento inteiro — este texto, e só ele, dentro de um link cujo
# destino é a rota da convocação. Mudar o texto, a rota ou acrescentar qualquer outra palavra do
# termo em volta volta a reprovar.
NOMEIA_A_TELA_VIZINHA = re.compile(
    r"<a href=\"\{% url 'interface:convocacao' [^\"]*\">Abrir a convocação desta lista</a>"
)

# **E a frase que diz a fronteira em vez de atravessá-la** (277, FR-18210, pedido do usuário de
# 01/01/2027). Ela separa ocupar de ser convocado, confirmar e se matricular. Inteira, e só ela.
DIZ_A_FRONTEIRA = (
    "Ter ocupante indica quem pode ser convocado. A confirmação da vaga e a matrícula vêm depois."
)

SEM_COMENTARIO = re.compile(
    r"\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}|^\s*#.*$|\"\"\".*?\"\"\"",
    re.S | re.M,
)


def visivel(caminho):
    """O arquivo sem comentário e sem docstring: o que ele de fato afirma a quem o lê na tela."""
    return SEM_COMENTARIO.sub(" ", caminho.read_text())


def afirmado(caminho):
    """O que a varredura de termos lê: o visível, menos a exceção nomeada da `UX-034`."""
    return NOMEIA_A_TELA_VIZINHA.sub(" ", visivel(caminho)).replace(DIZ_A_FRONTEIRA, " ")


@pytest.mark.parametrize("caminho", DA_016, ids=lambda item: item.name)
def test_nenhuma_superficie_da_016_afirma_o_que_ela_nao_conhece(caminho):
    corpo = afirmado(caminho).lower()
    achados = [
        f"{termo!r} — {porque}" for termo, porque in PROIBIDOS.items() if re.search(termo, corpo)
    ]
    assert achados == [], f"{caminho.name}: " + "; ".join(achados)


# --- A acentuação do que a tela diz ------------------------------------------------------------
# **Por que existe.** O percurso conduzido encontrou `"O deficit apurado de N vaga(s) sera a causa
# do ato, e a faixa anterior nao e revogada"` na tela — e o teste que cobria aquela ação afirmava a
# **mesma** grafia sem acento, de modo que ele prendia o defeito em vez de acusá-lo. A causa é a
# convenção deste repositório de escrever comentário de template sem acento: ela vazou para o texto
# visível, onde não vale.
#
# A varredura é só dos templates, porque em Python `ocupacao`, `apuracao` e `nao` são nome de
# módulo, de variável e de parâmetro — ali a ausência de acento é a regra, e não o defeito.
TEMPLATES_DA_016 = [caminho for caminho in DA_016 if caminho.suffix == ".html"]

SEM_MARCACAO = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|<[^>]*>", re.S)

# A forma sem acento de cada palavra que o texto da feature usa. Nenhuma delas é palavra
# portuguesa por si: encontrá-la no texto visível é sempre erro de digitação.
SEM_ACENTO = (
    "deficit",
    "sera",
    "nao",
    "apuracao",
    "ocupacao",
    "sucessao",
    "numero",
    "historico",
    "obsolescencia",
    "versao",
    "e imutavel",
)


def texto_visivel(caminho):
    """Só os nós de texto: sem comentário, sem tag e sem expressão de template.

    Atributo e nome de classe ficam de fora de propósito — `class="acoes"` e `situacao s-...` são
    identificadores, e exigir acento neles quebraria a folha de estilo.
    """
    return SEM_MARCACAO.sub(" ", visivel(caminho))


@pytest.mark.parametrize("caminho", TEMPLATES_DA_016, ids=lambda item: item.name)
def test_o_texto_visivel_da_016_esta_acentuado(caminho):
    corpo = texto_visivel(caminho).lower()
    achados = [
        palavra for palavra in SEM_ACENTO if re.search(rf"(?<![\w-]){palavra}(?![\w-])", corpo)
    ]

    assert achados == [], f"{caminho.name}: texto visível sem acento — {achados}"


def test_a_varredura_de_acento_enxerga_a_falta(tmp_path):
    """Uma varredura que nunca acusa aprova tudo, calada — e foi assim que o defeito passou."""
    arquivo = tmp_path / "sintetico.html"
    arquivo.write_text(
        "{% comment %}o deficit sem acento no comentario e permitido{% endcomment %}\n"
        '<p class="ocupacao">O deficit apurado nao foi revogado.</p>\n',
        encoding="utf-8",
    )

    corpo = texto_visivel(arquivo).lower()

    assert [p for p in SEM_ACENTO if re.search(rf"(?<![\w-]){p}(?![\w-])", corpo)] == [
        "deficit",
        "nao",
    ], "o comentário e o atributo ficam de fora; o texto visível, não"


def test_a_varredura_enxerga_um_termo_proibido():
    """Uma expressão que deixa de casar não falha: ela aprova tudo, calada."""
    corpo = "a tela dizia que o candidato foi convocado".lower()

    assert [termo for termo in PROIBIDOS if re.search(termo, corpo)] == [r"convocad"]


def test_a_varredura_descarta_comentario_e_docstring(tmp_path):
    """Sem isto, a prosa que explica a fronteira reprovaria a si própria."""
    arquivo = tmp_path / "sintetico.py"
    arquivo.write_text(
        '"""A convocação é da 019."""\n'
        "# matrícula também é dela\n"
        "def contar():\n"
        "    return 'vagas a ocupar'\n"
    )

    corpo = visivel(arquivo).lower()

    assert [termo for termo in PROIBIDOS if re.search(termo, corpo)] == []


def test_a_excecao_da_tela_vizinha_e_o_link_inteiro_e_nada_alem(tmp_path):
    """A exceção do RC-137 não vira brecha: só o link exato, para a rota exata, sai da leitura.

    Cada variação abaixo é um jeito de escrever o termo que a `UX-034` continua proibindo: o mesmo
    texto fora de link, o mesmo texto apontando para outra tela, outro texto para a mesma tela, e a
    frase que afirma o fato ao lado do link admitido.
    """
    admitido = (
        "<a href=\"{% url 'interface:convocacao' edital.id marco_id %}\">"
        "Abrir a convocação desta lista</a>"
    )
    casos = {
        "o link admitido": (admitido, []),
        "o texto fora de link": ("<p>Abrir a convocação desta lista</p>", [r"convoca[çc]"]),
        "o texto para outra rota": (
            admitido.replace("interface:convocacao", "interface:ocupacao"),
            [r"convoca[çc]"],
        ),
        # O nome da rota também casa: fora do link inteiro admitido, ele volta a ser lido.
        "outro texto para a rota": (
            admitido.replace("Abrir a convocação desta lista", "Ver os convocados"),
            [r"convoca[çc]", r"convocad"],
        ),
        "o fato ao lado do link": (
            admitido + "<p>3 candidatos foram convocados.</p>",
            [r"convocad"],
        ),
    }
    for nome, (html, esperado) in casos.items():
        arquivo = tmp_path / "sintetico.html"
        arquivo.write_text(html, encoding="utf-8")
        corpo = afirmado(arquivo).lower()
        assert [termo for termo in PROIBIDOS if re.search(termo, corpo)] == esperado, nome


def test_a_ocupacao_usa_a_excecao_e_ela_existe_so_ali():
    """A exceção é da tela da ocupação; os módulos Python da `016` continuam sem ela."""
    da_tela = ("ocupacao.html", "_vagas_da_lista.html")
    for nome in da_tela:
        assert NOMEIA_A_TELA_VIZINHA.search(visivel(TEMPLATES / nome)), nome
    assert DIZ_A_FRONTEIRA in visivel(TEMPLATES / "ocupacao.html")
    for caminho in DA_016:
        if caminho.name not in da_tela:
            assert not NOMEIA_A_TELA_VIZINHA.search(visivel(caminho)), caminho.name


def test_as_frases_da_277_nao_afirmam_o_que_a_ocupacao_nao_conhece():
    """O módulo que escreve os motivos lê a desistência registrada, e por isso importa a `019`. O
    que se confere são as frases, e não os nomes de campo."""
    import ast

    arvore = ast.parse((RAIZ / "interface/vagas_explicadas.py").read_text())
    prosa = {
        id(no.body[0].value)
        for no in ast.walk(arvore)
        if isinstance(no, ast.Module | ast.FunctionDef)
        and no.body
        and isinstance(no.body[0], ast.Expr)
    }
    frases = [
        no.value.lower()
        for no in ast.walk(arvore)
        if isinstance(no, ast.Constant)
        and isinstance(no.value, str)
        and id(no) not in prosa
        and " " in no.value
    ]
    assert len(frases) > 20
    achados = [(termo, frase) for frase in frases for termo in PROIBIDOS if re.search(termo, frase)]
    assert achados == []
