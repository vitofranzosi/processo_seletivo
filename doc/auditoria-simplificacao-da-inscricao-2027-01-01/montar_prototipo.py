"""Junta as telas gravadas por `medir_jornada.py` num protótipo navegável de um arquivo só.

`python3 montar_prototipo.py <pasta telas> <raiz do backend>`. São as telas reais do portal, com
dados fictícios; só o toque indicado funciona, e nada sai do navegador.
"""

import base64
import json
import re
import sys
from pathlib import Path

TELAS, BACKEND = Path(sys.argv[1]), Path(sys.argv[2])
ESTATICOS = {
    "portal/": BACKEND / "processo_seletivo/portal/static/portal/",
    "shared/": BACKEND / "processo_seletivo/shared/static/shared/",
}
AQUI = Path(__file__).parent


def arquivo(nome):
    raiz = next(r for r in ESTATICOS if nome.startswith(r))
    return ESTATICOS[raiz] / nome[len(raiz) :]


def folha(nome):
    css = arquivo(nome).read_text()

    def embutir(m):
        alvo = m.group(1).strip("\"'")
        caminho = arquivo(nome).parent / alvo
        if alvo.startswith("data:") or not caminho.is_file():
            return "url()" if not alvo.startswith("data:") else m.group(0)
        if caminho.suffix != ".svg":
            return "url()"
        dados = base64.b64encode(caminho.read_bytes()).decode()
        return f"url(data:image/svg+xml;base64,{dados})"

    return re.sub(r"url\(([^)]+)\)", embutir, css)


LOGO = base64.b64encode(arquivo("shared/marca/gps.svg").read_bytes()).decode()


def limpar(html):
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    html = re.sub(r"<link\b[^>]*>", "", html)
    html = re.sub(r"<input[^>]*csrfmiddlewaretoken[^>]*>", "", html)
    html = re.sub(r'\s(?:action|hx-[a-z-]+|href)="[^"]*"', "", html)
    html = re.sub(
        r'<img class="logo-do-gps"[^>]*>',
        f'<img class="logo-do-gps" src="data:image/svg+xml;base64,{LOGO}" alt="GPS" width="103" height="28">',
        html,
    )
    return html.replace("</head>", "__FOLHAS__</head>")


INSCREVER = "#vaga-VAGA form.convite button"
ESCOLHER = "#documentos li:nth-child({}) .botao-arquivo"
ANEXAR = "#documentos li:nth-child({}) button.acao:not(.perigo)"
COMUM_ANTES = [
    ["vaga", INSCREVER, 1, "Toca em Inscrever-se nesta vaga"],
    ["email", "#email", 1, "Digita o e-mail", "pessoa@exemplo.test"],
    ["email", "button.principal", 1, "Toca em Receber código de acesso"],
    ["codigo", "#codigo", 1, "Digita o código que chegou", "482913"],
]
COMUM_DEPOIS = [
    ["anexado-2", "button.principal", 1, "Toca em Revisar inscrição"],
    ["revisao", "#veracidade", 1, "Marca a primeira declaração", True],
    ["revisao", "#ciencia", 1, "Marca a segunda declaração", True],
    ["revisao", "button.principal", 1, "Toca em Enviar inscrição"],
    ["enviada", "", 0, "Inscrição enviada"],
]
ROTEIROS = {
    "hoje": [
        *COMUM_ANTES,
        ["codigo", "button.principal", 1, "Toca em Entrar"],
        [
            "vaga-de-novo",
            INSCREVER,
            1,
            "Volta à vaga e toca em Inscrever-se outra vez",
            None,
            "sobra",
        ],
        ["inscricao", "#modalidade", 2, "Escolhe a modalidade"],
        ["inscricao", ESCOLHER.format(1), 3, "Escolhe o diploma (três toques no celular)"],
        ["escolhido-0", ANEXAR.format(1), 1, "Toca em Anexar", None, "sobra"],
        ["anexado-1", ESCOLHER.format(2), 3, "Escolhe o histórico (três toques)"],
        ["escolhido-1", ANEXAR.format(2), 1, "Toca em Anexar", None, "sobra"],
        *COMUM_DEPOIS,
    ],
    "proposta": [
        *COMUM_ANTES,
        ["codigo", "button.principal", 1, "Confirma o código, e a inscrição já abre"],
        ["inscricao", "#modalidade", 2, "Escolhe a modalidade"],
        ["inscricao", ESCOLHER.format(1), 3, "Escolhe o diploma, que já fica anexado"],
        ["anexado-1", ESCOLHER.format(2), 3, "Escolhe o histórico, que já fica anexado"],
        *COMUM_DEPOIS,
    ],
}

telas = {}
for lado, passos in ROTEIROS.items():
    for passo in passos:
        telas[f"{lado}/{passo[0]}"] = limpar((TELAS / lado / f"{passo[0]}.html").read_text())
vaga = re.search(
    r'id="vaga-([0-9a-f-]{36})"[^>]*>(?:(?!id="vaga-).)*?Informática 3<', telas["hoje/vaga"], re.S
)
for passos in ROTEIROS.values():
    for passo in passos:
        passo[1] = passo[1].replace("VAGA", vaga.group(1))

modelo = (AQUI / "prototipo.modelo.html").read_text()
css = "\n".join(folha(n) for n in ("shared/tokens.css", "portal/portal.css", "shared/situacao.css"))
seguro = lambda valor: json.dumps(valor, ensure_ascii=False).replace("</", "<\\/")  # noqa: E731
(AQUI / "prototipo.html").write_text(
    modelo.replace("/*TELAS*/", seguro(telas))
    .replace("/*ROTEIROS*/", seguro(ROTEIROS))
    .replace("/*FOLHAS*/", seguro(css))
)
