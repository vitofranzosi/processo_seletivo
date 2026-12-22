"""Um nome para cada ato, e um nome que diz o canal (U2; B7 e B8 da auditoria de 17/12/2026).

**Por que existe.** O Centro dizia "Classificar a lista", e Minhas atividades, o título e o botão da
tela diziam "Emitir a ordem": a mesma providência com dois nomes, e a ponte era só a linha pequena
"no GPS: …". E seis nomes parecidos para avisar e publicar, com a diferença escrita só em dois. O
usuário escolheu os nomes em 22/12/2026 (`doc/decisao-um-nome-para-cada-ato-2026-12-22.md`).

**O que este teste prende.** A tabela — os nomes escolhidos, em `conceitos.CONCEITOS` e
`conceitos.CANAIS` —, e a ausência dos nomes antigos como rótulo na interface da gestão: nos
templates, fora de comentário, e nas frases do código da interface, fora de docstring e comentário.
O termo do GPS sobrevive só em `termo` e na derivação (`andamento.py`), que é de onde o Centro tira
o "no GPS: …"; a tela o escreve por `{% termo_do_ato %}`, e não por texto.

**O portal não entra.** "Resultados divulgados" é a seção da página pública que lista documentos
publicados, e a regra da U2 é não mexer no que o candidato lê quando há documento envolvido.
"""

import ast
import re
from pathlib import Path

import pytest

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import centro, conceitos
from processo_seletivo.interface import providencias as pr
from processo_seletivo.interface.providencias import Providencia

RAIZ = Path(__file__).resolve().parents[2] / "processo_seletivo"
TEMPLATES = sorted((RAIZ / "interface/templates/interface").rglob("*.html"))
# A derivação guarda o termo do GPS de propósito: é a frase com que `agrupar` junta e de onde o
# Centro escreve o "no GPS: …". A tela lê `Providencia.nome`.
CODIGO = sorted(
    caminho
    for caminho in (RAIZ / "interface").rglob("*.py")
    if caminho.name != "andamento.py" and "templatetags" not in caminho.parts
) + [RAIZ / "convocacao/domain/vocabulario_do_canal.py"]

#: Os nomes escolhidos pelo usuário em 22/12/2026, ato a ato. Mudá-los é decisão dele.
NOMES_DOS_ATOS = {
    a.RELACAO: "Congelar a relação",
    a.SEMENTE: "Obter a semente pública",
    a.ORDEM: "Classificar a lista",
    a.CORTE: "Definir até onde se chama",
    a.APURACAO: "Definir quem ocupa cada vaga",
}
NOMES_DAS_PAGINAS = {
    "avisos": "Avisos por e-mail aos candidatos",
    "comunicados": "Comunicados na página do Edital",
    "convocados": "Publicação da lista de convocados",
    "inscricoes": "Publicações das inscrições",
    "resultados": "Publicação dos resultados",
}

#: Os rótulos que saíram. Com maiúscula: é como rótulo, título e botão que eles apareciam; a frase
#: corrida que usa o verbo ("a ordem emitida") continua português, e não rótulo de ato.
ANTIGOS = (
    "Emitir a ordem",
    "Emitir o corte",
    "Apurar a ocupação",
    "Observar a extração",
    "Observar a ocorrência",
    "Fixar os participantes",
    "Distribuir as vagas entre as listas",
    "Situação deste recorte",
    "Emissão da ordem",
    "Ordenar o marco",
    "Cortar o marco",
    "Avisos aos candidatos",
    "Aviso aos candidatos",
    "Comunicados do Edital",
    "Comunicado do Edital",
    "Publicação das convocações",
    "Resultados divulgados",
    "Emitir a comunicação",
    "Comunicações que ainda não saíram",
)

SEM_COMENTARIO = re.compile(r"\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}|\{#.*?#\}", re.S)
NO_GPS = re.compile(r"no GPS:[^<{]*")


def _visivel(caminho):
    return NO_GPS.sub(" ", SEM_COMENTARIO.sub(" ", caminho.read_text()))


def _frases(caminho):
    """As frases do módulo, sem docstring: o que ele pode pôr na tela."""
    arvore = ast.parse(caminho.read_text())
    docstrings = set()
    for no in ast.walk(arvore):
        corpo = getattr(no, "body", None)
        if isinstance(corpo, list) and corpo:
            primeiro = corpo[0]
            if isinstance(primeiro, ast.Expr) and isinstance(primeiro.value, ast.Constant):
                docstrings.add(id(primeiro.value))
    return [
        no.value
        for no in ast.walk(arvore)
        if isinstance(no, ast.Constant) and isinstance(no.value, str) and id(no) not in docstrings
    ]


def test_a_tabela_tem_os_nomes_escolhidos():
    assert {chave: conceitos.CONCEITOS[chave]["simples"] for chave in NOMES_DOS_ATOS} == (
        NOMES_DOS_ATOS
    )
    assert conceitos.CANAIS == NOMES_DAS_PAGINAS


def test_a_relacao_nao_repete_o_termo():
    """O nome escolhido é o próprio termo: "no GPS: congelar a relação" repetiria o título."""
    assert conceitos.repete_o_termo(a.RELACAO)
    assert not any(
        conceitos.repete_o_termo(chave) for chave in (a.SEMENTE, a.ORDEM, a.CORTE, a.APURACAO)
    )


def test_a_frase_da_apuracao_diz_que_a_comissao_confere_e_nao_escolhe():
    curta = conceitos.CONCEITOS[a.APURACAO]["curta"]
    assert "regra do Edital e da lei" in curta
    assert "confere e confirma" in curta and "não escolhe" in curta


@pytest.mark.parametrize(
    ("natureza", "ato", "nome"),
    [
        (a.ORDEM, "Emitir a ordem", "Classificar a lista"),
        (a.ORDEM, "Emitir a ordem sucessora", "Classificar a lista"),
        (a.CORTE, "Emitir o corte", "Definir até onde se chama"),
        (a.APURACAO, "Apurar a ocupação", "Definir quem ocupa cada vaga"),
        (a.SEMENTE, "Observar a extração", "Obter a semente pública"),
        (a.RELACAO, "Congelar a relação", "Congelar a relação"),
        (a.RELACAO, "Congelar a relação sucessora", "Congelar a relação sucessora"),
    ],
)
def test_a_providencia_mostra_o_nome_e_guarda_o_termo(natureza, ato, nome):
    """Minhas atividades e o "Próximo nesta lista" leem `nome`; a junção e o Centro, `ato`."""
    providencia = Providencia(natureza=natureza, chave=(natureza,), onde="", ato=ato, situacao="")
    assert providencia.nome == nome
    assert providencia.ato == ato


@pytest.mark.parametrize("situacao", [a.PENDENTE, a.AGUARDA, a.IMPEDIDO])
def test_o_centro_da_o_nome_tambem_ao_ato_que_espera(situacao):
    """A tabela por lista dizia "Emitir o corte" na célula que aguarda o prazo de recurso, onde
    Minhas atividades dizia "Definir até onde se chama" (revisão do PR da U2)."""
    celula = a.Celula(situacao, natureza=a.CORTE, ato="Emitir o corte")
    assert centro.CelulaNaFase("corte", celula).ato == "Definir até onde se chama"
    lista = centro.ListaNoCentro("Ampla", "Ampla", [], False, espera=celula)
    assert lista.ato_da_espera == "Definir até onde se chama"


def test_a_celula_feita_fica_como_a_derivacao_a_escreveu():
    celula = a.Celula(a.FEITO, natureza=a.CORTE, ato="Corte emitido")
    assert centro.CelulaNaFase("corte", celula).ato == "Corte emitido"


def test_a_espera_juntada_da_o_nome_de_cada_ato():
    """A junção das esperas pela mesma razão punha "ato; ato" e guardava só a primeira natureza: o
    nome trocava a linha inteira por "Classificar a lista", e o corte sumia."""

    def esperando(natureza, ato):
        return Providencia(
            natureza=natureza,
            chave=(natureza,),
            onde="Cefor",
            lugar="Cefor",
            ato=ato,
            situacao=a.AGUARDA,
            razao="Aguarda o fim das inscrições.",
        )

    [item] = pr.agrupar(
        [esperando(a.ORDEM, "Emitir a ordem"), esperando(a.CORTE, "Emitir o corte")]
    )
    assert item.ato == "Emitir a ordem; Emitir o corte"
    assert item.nome == "Classificar a lista; Definir até onde se chama"


@pytest.mark.parametrize("caminho", TEMPLATES, ids=lambda caminho: caminho.name)
def test_nenhum_template_da_gestao_usa_o_nome_antigo(caminho):
    texto = _visivel(caminho)
    assert [antigo for antigo in ANTIGOS if antigo in texto] == []


@pytest.mark.parametrize("caminho", CODIGO, ids=lambda caminho: caminho.name)
def test_nenhuma_frase_da_interface_usa_o_nome_antigo(caminho):
    frases = [NO_GPS.sub(" ", frase) for frase in _frases(caminho)]
    achados = [antigo for frase in frases for antigo in ANTIGOS if antigo in frase]
    assert achados == []
