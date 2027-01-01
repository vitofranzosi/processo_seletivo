"""Junta as telas reais e as propostas num arquivo só, para comparar (não é teste da suíte).

`python montar_prototipo.py <telas de hoje> <telas da opção A> <backend>`. As pastas são as que
`percorrer_modelos.py` grava. As propostas são as telas de hoje, mudadas aqui no navegador: servem para
decidir, e não são código para aplicar. Dados fictícios.
"""

import base64
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HOJE, OPCAO_A, BACKEND = (Path(p) for p in sys.argv[1:4])
AQUI = Path(__file__).parent
MODELO = "ingresso-por-titulos-com-reserva"
TAMANHOS = {"celular": (375, 812), "computador": (1280, 800)}
TELAS = [
    ("selecao", "1. Escolha da vaga"),
    ("link", "2. Quem chega pelo link do Polo Castelo"),
    ("documentos", "3. Documentos"),
]
LADOS = {
    "selecao": [
        ["hoje", "Hoje", "Os mesmos requisitos em cada uma das cinco vagas."],
        ["b", "Opção B, a recomendada", "A primeira vaga aberta. As outras dizem que é o mesmo, e abrem com um toque."],
        ["a", "Opção A", "Um bloco para todas, antes das vagas. O primeiro botão desce."],
    ],
    "documentos": [
        ["hoje", "Hoje", "“Somente PDF, até 10 MB” aparece dez vezes."],
        ["b", "Proposta", "A regra aparece uma vez, e a lista fica mais junta."],
    ],
}
LADOS["link"] = [
    ["hoje", "Hoje", "O cartão abre no alto, inteiro."],
    ["b", "Opção B, a recomendada", "A vaga do link vem aberta, igual a hoje."],
    ["a", "Opção A", "O cartão não mostra os requisitos: eles ficaram mais acima."],
]
RECOLHER = """alvo => {
  document.querySelectorAll('.perfil').forEach((cartao, n) => {
    const corpo = cartao.querySelector('.corpo-vaga');
    if (!corpo || !n) return;
    const dobra = document.createElement('details');
    const nome = document.createElement('summary');
    dobra.className = 'iguais'; nome.textContent = 'Mesmos requisitos e documentos';
    corpo.before(dobra); dobra.append(nome, corpo); dobra.open = n === alvo;
  });
}"""
JUNTAR = """() => {
  const lista = document.querySelector('.requisitos-lista');
  lista.classList.add('compacta');
  lista.previousElementSibling.textContent =
    'Somente PDF, até 10 MB cada um. O arquivo é anexado assim que você o escolhe.';
  lista.querySelectorAll('.limite, [data-nome-do-arquivo]').forEach(e => e.remove());
  lista.querySelectorAll('.botao-arquivo').forEach(e => { e.textContent = 'Escolher PDF'; });
}"""
MEDIR = """() => {
  const botao = document.querySelector('.perfil button');
  return {
    telas: document.documentElement.scrollHeight / innerHeight,
    botao: botao && botao.getBoundingClientRect().top / innerHeight,
    lado: document.documentElement.scrollWidth - innerWidth,
  };
}"""


def folha():
    partes = ["shared/static/shared/tokens.css", "shared/static/shared/situacao.css"]
    partes.append("portal/static/portal/portal.css")
    css = "\n".join((BACKEND / "processo_seletivo" / p).read_text() for p in partes)
    css += (AQUI / "proposta.css").read_text()
    return re.sub(r"url\((?!['\"]?data:)[^)]*\)", "url()", css)


def limpar(html):
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    html = re.sub(r"<link\b[^>]*>", "", html)
    html = re.sub(r"<input[^>]*csrfmiddlewaretoken[^>]*>", "", html)
    html = re.sub(r'\s(?:action|hx-[a-z-]+)="[^"]*"', "", html)
    html = re.sub(r'\shref="(?!#)[^"]*"', ' href="#"', html)
    marca = (BACKEND / "processo_seletivo/shared/static/shared/marca/gps.svg").read_bytes()
    logo = base64.b64encode(marca).decode()
    return re.sub(
        r'(<img class="logo-do-gps"[^>]*src=")[^"]*', rf"\1data:image/svg+xml;base64,{logo}", html
    )


def principal():
    css, telas, medidas = folha(), {}, {}
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        for onde, (largura, altura) in {**TAMANHOS, "ampliada": (190, 430)}.items():
            de = "celular" if onde == "ampliada" else onde
            for tela, _ in TELAS:
                arquivo = "inscricao-com-reserva" if tela == "documentos" else "selecao"
                for lado, *_resto in LADOS[tela]:
                    pasta = OPCAO_A if lado == "a" else HOJE
                    html = limpar((pasta / MODELO / de / f"{arquivo}.html").read_text())
                    pagina = navegador.new_page(viewport={"width": largura, "height": altura})
                    pagina.set_content(html.replace("</head>", f"<style>{css}</style></head>"))
                    if lado == "b" and tela == "documentos":
                        pagina.evaluate(JUNTAR)
                    elif lado == "b":
                        pagina.evaluate(RECOLHER, 1 if tela == "link" else -1)
                    medidas[f"{onde}/{tela}/{lado}"] = pagina.evaluate(MEDIR)
                    if onde != "ampliada":
                        corpo = pagina.content()
                        telas[f"{tela}/{lado}"] = re.sub(r"<style>.*?</style>", "", corpo, flags=re.S)
                    pagina.close()
    texto = (AQUI / "prototipo.modelo.html").read_text()
    for marca, valor in (
        ("TELAS", telas), ("FOLHA", css), ("MEDIDAS", medidas), ("ROTEIRO", TELAS), ("LADOS", LADOS),
    ):
        texto = texto.replace(
            f"/*{marca}*/", json.dumps(valor, ensure_ascii=False).replace("</", "<\\/")
        )
    (AQUI / "prototipo.html").write_text(texto)
    (AQUI / "medidas-do-prototipo.json").write_text(
        json.dumps(medidas, ensure_ascii=False, indent=1) + "\n"
    )


principal()
