"""Gera a seção "Os atos, um a um" do protótipo, lendo as frases do código do GPS.

    python3 doc/proposta-entendendo-o-gps-2026-12-22/prototipo/atos.py

**As frases não são redigidas aqui.** O nome de cada ato, o termo do GPS e as três frases — o que
faz, por que existe, o que acontece ao confirmar — vêm de `CONCEITOS`, em
`backend/processo_seletivo/interface/conceitos.py`, que é a tabela que o Centro de Controle lê e que
a decisão de 22/12/2026 (#679) alinhou. Copiá-las à mão criaria a segunda redação que aquele PR
existiu para acabar: a Documentação diria "emitir a ordem" no dia em que a tela passasse a dizer
outra coisa.

O arquivo é lido como texto, pela árvore sintática, e não importado: importar pediria o Django
configurado, e este roteiro roda só com o Python.

O que **é** daqui: a ordem, os grupos e quem pratica. A fase de cada ato é a do Centro
(`interface/centro.py`, `_DA_NATUREZA`), e o responsável é o da derivação
(`interface/andamento.py`).
"""

import ast
import html
import re
from pathlib import Path

AQUI = Path(__file__).parent
CONCEITOS_PY = AQUI.parents[2] / "backend" / "processo_seletivo" / "interface" / "conceitos.py"

CONDUZ = "Quem conduz a seleção"
#: (título do grupo, a frase que o apresenta, [(chave em CONCEITOS, fase no Centro, quem pratica)])
GRUPOS = (
    (
        "Para avaliar",
        "Os atos de uma Etapa de Avaliação. O GPS os trata como partes de um mesmo trabalho.",
        [
            (
                "ETAPA",
                "Avaliação",
                "Quem conduz distribui e consolida; os avaliadores alocados avaliam",
            )
        ],
    ),
    (
        "Para classificar por sorteio",
        "Três atos, nesta ordem, no lugar de “classificar a lista”. O terceiro já produz a ordem.",
        [
            ("RELACAO", "Classificação", CONDUZ),
            ("SEMENTE", "Classificação", CONDUZ),
            ("SORTEIO", "Classificação", CONDUZ),
        ],
    ),
    (
        "Para classificar pelas notas",
        "Um ato por lista, depois de consolidadas as Etapas que o marco classificatório enumera.",
        [("ORDEM", "Classificação", CONDUZ)],
    ),
    (
        "Para divulgar e rever",
        "A classificação só é oficial depois de divulgada, e só é definitiva depois dos recursos.",
        [
            ("RESULTADO", "Resultado e recursos", "Publicador"),
            ("RECURSO", "Resultado e recursos", "Julgador de recursos"),
        ],
    ),
    (
        "Para chegar às vagas",
        "Dois atos que leem a classificação. Nenhum deles espera o resultado definitivo.",
        [("CORTE", "Vagas", CONDUZ), ("APURACAO", "Vagas", CONDUZ)],
    ),
    (
        "Para ocupar as vagas",
        "O ciclo que se repete até toda vaga ter dono, ou a lista acabar.",
        [
            ("CONVOCACAO", "Convocação", CONDUZ),
            ("CONFERIR", "Convocação", "Quem conduz, ou o membro alocado à conferência"),
        ],
    ),
)
CAMPOS = (("curta", "O que faz"), ("porque", "Por que existe"), ("ao_confirmar", "Ao confirmar"))


def ler_conceitos():
    """`{CHAVE: {simples, termo, curta, porque, ao_confirmar}}` e as chaves do jargão."""
    arvore = ast.parse(CONCEITOS_PY.read_text())
    conceitos, jargao = {}, set()
    for no in arvore.body:
        if not isinstance(no, ast.Assign) or not isinstance(no.targets[0], ast.Name):
            continue
        nome = no.targets[0].id
        if nome == "CONCEITOS":
            # Pelo índice, e não por `zip(strict=True)`: o roteiro roda no Python do sistema, que
            # no macOS ainda é o 3.9, e lá o `zip` não aceita o argumento.
            for i, chave in enumerate(no.value.keys):
                conceitos[chave.attr] = ast.literal_eval(no.value.values[i])
        elif nome == "JARGAO":
            jargao = {elemento.attr for elemento in no.value.args[0].elts}
    return conceitos, jargao


def secao():
    conceitos, jargao = ler_conceitos()
    s = []
    for titulo, frase, atos in GRUPOS:
        s.append(f"  <h3>{html.escape(titulo)}</h3>\n  <p>{html.escape(frase)}</p>")
        for chave, fase, quem in atos:
            dados = conceitos[chave]
            # O "no GPS: …" só para o jargão, e nunca quando repetiria o nome (a regra do Centro).
            termo = ""
            if chave in jargao and dados["termo"].lower() != dados["simples"].lower():
                termo = f' <span class="no-gps">{html.escape(dados["termo"])}</span>'
            s.append('  <article class="conceito ato-ficha">')
            s.append(
                f"    <header><h4>{html.escape(dados['simples'])}</h4>{termo}"
                f'<span class="fase">Fase: {html.escape(fase)}</span>'
                f'<p class="frase">{html.escape(quem)}.</p></header>'
            )
            s.append("    <dl>")
            for campo, rotulo in CAMPOS:
                s.append(f"      <dt>{rotulo}</dt><dd>{html.escape(dados[campo])}</dd>")
            s.append("    </dl>\n  </article>")
    return "\n".join(s)


def main():
    pagina = AQUI / "index.html"
    marca = re.compile(r"(<!-- atos -->).*?(<!-- /atos -->)", re.S)
    novo = secao()
    texto, trocas = marca.subn(lambda m: f"{m.group(1)}\n{novo}\n{m.group(2)}", pagina.read_text())
    if trocas != 1:
        raise SystemExit(f"index.html: esperava uma marca 'atos', achei {trocas}")
    pagina.write_text(texto)
    print(f"{sum(len(atos) for _, _, atos in GRUPOS)} atos gravados em {pagina.name}")


if __name__ == "__main__":
    main()
