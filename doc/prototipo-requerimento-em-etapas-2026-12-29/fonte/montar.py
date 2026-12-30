"""Monta `prototipo.html`, um arquivo só, com a folha e os scripts **reais** do portal embutidos.

    python doc/prototipo-requerimento-em-etapas-2026-12-29/fonte/montar.py

Nada daqui vai para o sistema. A folha do GPS entra inteira e sem mudança; o que o protótipo
acrescenta está em `acrescimos.css`, e é o tamanho real do que o desenho pediria.
"""

import ast
import json
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PS = AQUI.parents[2] / "backend" / "processo_seletivo"
ler = lambda p: Path(p).read_text(encoding="utf-8")  # noqa: E731


def paises():
    arvore = ast.parse(ler(PS / "requerimentos/domain/paises.py"))
    for no in arvore.body:
        if isinstance(no, ast.Assign) and getattr(no.targets[0], "id", "") == "_PAISES":
            return ast.literal_eval(no.value)
    raise SystemExit("a lista de países mudou de forma")


municipios = json.loads(ler(PS / "shared/static/shared/municipios.json"))["estados"]
scripts = {n: ler(PS / f"portal/static/portal/{n}.js") for n in ("data", "telefone", "cpf")}
# O calendário preenche por script e não avisa ninguém; a página precisa saber que a data mudou para
# mostrar a parte do responsável. É a única linha que o protótipo pede a um script existente.
scripts["data"] = scripts["data"].replace(
    'dialogo.close("escolhida");',
    'campo.dispatchEvent(new Event("change", {bubbles: true}));\n      dialogo.close("escolhida");',
)
dados = {"municipios": municipios, "paises": paises(), "scripts": scripts}
logo = re.sub(r"<\?xml.*?\?>", "", ler(PS / "shared/static/shared/marca/gps.svg"))
logo = logo.replace("<svg", '<svg class="logo-do-gps" role="img" aria-label="GPS"', 1)

html = ler(AQUI / "pagina.html")
for marca, texto in {
    "/*TOKENS*/": ler(PS / "shared/static/shared/tokens.css"),
    "/*PORTAL*/": ler(PS / "portal/static/portal/portal.css"),
    "/*ACRESCIMOS*/": ler(AQUI / "acrescimos.css"),
    "<!--LOGO-->": logo,
    "/*DADOS*/": "window.DADOS = " + json.dumps(dados, ensure_ascii=False).replace("</", "<\\/") + ";",
    "/*PROTOTIPO*/": ler(AQUI / "prototipo.js"),
}.items():
    assert marca in html, marca
    html = html.replace(marca, texto, 1)
(AQUI.parent / "prototipo.html").write_text(html, encoding="utf-8")
print(f"{len(html) / 1024:.0f} KB")
