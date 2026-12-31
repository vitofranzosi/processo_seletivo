"""Monta os dois protótipos num arquivo cada, com a casca e as folhas reais da gestão.

A casca é o HTML que o GPS respondeu em `/gestao/acessos` (banco descartável, 30/12/2026); as folhas
são lidas do repositório na hora, de modo que o protótipo acompanha a identidade visual do dia em que
for remontado. Nada aqui é código do produto: `python3 montar.py`, e abra os `.html` no navegador.
"""

import base64
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).parent
RAIZ = AQUI.parents[2] / "backend" / "processo_seletivo"
FOLHAS = [
    "shared/static/shared/tokens.css",
    *[
        f"interface/static/interface/gestao/{nome}.css"
        for nome in ("base", "moldura", "impressao", "componentes", "formularios", "tabelas", "telas")
    ],
    "interface/static/interface/telas/acessos.css",
    "interface/static/interface/telas/equipe.css",
]
MARCA = RAIZ / "shared/static/shared/marca"


def ler(nome):
    return (AQUI / nome).read_text(encoding="utf-8")


def dados(arquivo):
    return "data:image/svg+xml;base64," + base64.b64encode((MARCA / arquivo).read_bytes()).decode()


def casca():
    html = ler("casca.html")
    antes, resto = html.split("<main", 1)
    depois = resto.split("</main>", 1)[1]
    cabeca, corpo = antes.split("</head>", 1)
    # Tudo o que apontava para o servidor sai: folhas, ícones, script, formulário de sair.
    corpo = re.sub(r"<script[^>]*></script>", "", corpo)
    corpo = re.sub(r'<input type="hidden" name="csrfmiddlewaretoken"[^>]*>', "", corpo)
    corpo = re.sub(r'src="/static/shared/marca/gps\.svg[^"]*"', f'src="{dados("gps.svg")}"', corpo)
    corpo = re.sub(
        r'src="/static/shared/marca/gps-simbolo\.svg[^"]*"', f'src="{dados("gps-simbolo.svg")}"', corpo
    )
    corpo = re.sub(r'href="/gestao/[^"]*"', 'href="#"', corpo)
    corpo = re.sub(r'action="/gestao/[^"]*"', 'action="#"', corpo)
    return corpo, depois


def montar(saida, titulo, miolo, script, extras=()):
    # `python3 montar.py nome.html` remonta só aquele.
    if sys.argv[1:] and saida not in sys.argv[1:]:
        return
    estilo = "\n".join(
        (RAIZ / folha).read_text(encoding="utf-8") for folha in [*FOLHAS, *extras]
    )
    corpo, depois = casca()
    html = (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{titulo}</title><style>{estilo}\n{ler('proto.css')}</style></head>"
        f'{corpo}<main id="conteudo" tabindex="-1">{ler(miolo)}</main>{depois}'
    )
    html = html.replace("</body>", f"<script>{ler('comum.js')}\n{ler(script)}</script></body>")
    (AQUI.parent / saida).write_text(html, encoding="utf-8")
    print(saida, len(html))


montar(
    "prototipo-concessao.html",
    "Protótipo: conceder várias responsabilidades de uma vez",
    "concessao.html",
    "concessao.js",
)
montar(
    "prototipo-equipe.html",
    "Protótipo: responsabilidades por Processo, na Equipe do Processo",
    "equipe.html",
    "equipe.js",
)
montar(
    "prototipo-equipe-rodada-2.html",
    "Protótipo: a equipe do Processo com várias responsabilidades por pessoa",
    "equipe2.html",
    "equipe2.js",
)
montar(
    "prototipo-constituicao.html",
    "Protótipo: da portaria ao primeiro Edital",
    "constituicao.html",
    "constituicao.js",
)
montar(
    "prototipo-dois-niveis.html",
    "Protótipo: um papel, dois alcances",
    "niveis.html",
    "niveis.js",
)
montar(
    "prototipo-dar-acesso.html",
    "Protótipo: quem, onde e o quê, numa página",
    "acesso.html",
    "acesso.js",
    extras=[
        "interface/static/interface/telas/lista.css",
        "interface/static/interface/telas/centro.css",
        "interface/static/interface/telas/processo.css",
    ],
)
