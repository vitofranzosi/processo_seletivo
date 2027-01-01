"""Junta as telas reais, de hoje e da proposta, num arquivo só para comparar lado a lado.

`python3 montar_prototipo.py <pasta hoje> <pasta proposta> <backend da proposta>`. As pastas são as que
`percorrer_modelos.py` grava; os dados são fictícios, e nada sai do navegador.
"""

import base64
import json
import re
import subprocess
import sys
from pathlib import Path

HOJE, PROPOSTA, BACKEND = (Path(p) for p in sys.argv[1:4])
AQUI = Path(__file__).parent
MODELO = "ingresso-por-titulos-com-reserva"
TELAS = [
    ("comprovante", "1. Depois de enviar", "O que aconteceu e o que fazer vêm primeiro. A prova fica a um toque."),
    ("selecao", "2. Escolha da vaga", "O que vale para todas as vagas aparece uma vez, e não cinco."),
    ("inscricao-com-reserva", "3. Sua inscrição", "Os dados do Edital vêm para cá. A regra do PDF aparece uma vez."),
    ("revisao", "4. Revisão", "Só se confere e se declara. Nenhum campo para preencher."),
]


def folha(nome, *, de_hoje):
    """A de hoje sai do commit, e a da proposta, do arquivo com o rascunho aplicado."""
    app, resto = nome.split("/", 1)
    relativo = f"processo_seletivo/{app}/static/{app}/{resto}"
    if de_hoje:
        css = subprocess.run(
            ["git", "-C", str(BACKEND), "show", f"HEAD:backend/{relativo}"],
            capture_output=True, text=True, check=True,
        ).stdout
    else:
        css = (BACKEND / relativo).read_text()
    return re.sub(r"url\((?!['\"]?data:)[^)]*\)", "url()", css)


def limpar(html, folhas):
    nomes = re.findall(r'<link[^>]*rel="stylesheet"[^>]*href="/static/([^"?]+)', html)
    css = "\n".join(folhas(n) for n in nomes)
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    html = re.sub(r"<link\b[^>]*>", "", html)
    html = re.sub(r"<input[^>]*csrfmiddlewaretoken[^>]*>", "", html)
    html = re.sub(r'\s(?:action|hx-[a-z-]+)="[^"]*"', "", html)
    html = re.sub(r'\shref="(?!#)[^"]*"', ' href="#"', html)
    logo = base64.b64encode(
        (BACKEND / "processo_seletivo/shared/static/shared/marca/gps.svg").read_bytes()
    ).decode()
    html = re.sub(r'(<img class="logo-do-gps"[^>]*src=")[^"]*', rf"\1data:image/svg+xml;base64,{logo}", html)
    return html, css


def principal():
    telas, folhas = {}, {}
    for lado, pasta in (("hoje", HOJE), ("proposta", PROPOSTA)):
        for onde in ("celular", "computador"):
            for nome, *_ in TELAS:
                html = (pasta / MODELO / onde / f"{nome}.html").read_text()
                corpo, css = limpar(html, lambda n, lado=lado: folha(n, de_hoje=lado == "hoje"))
                telas[f"{lado}/{nome}"] = corpo
                folhas[lado] = css
    medidas = {}
    for lado, pasta in (("hoje", HOJE), ("proposta", PROPOSTA)):
        for onde in ("celular", "computador"):
            for passo in json.loads((pasta / MODELO / onde / "passos.json").read_text()):
                if "alturas" in passo:
                    medidas[f"{lado}/{onde}/{passo['tela']}"] = round(passo["alturas"], 1)
    pagina = (AQUI / "prototipo.modelo.html").read_text()
    for marca, valor in (("TELAS", telas), ("FOLHAS", folhas), ("MEDIDAS", medidas), ("ROTEIRO", TELAS)):
        pagina = pagina.replace(f"/*{marca}*/", json.dumps(valor, ensure_ascii=False).replace("</", "<\\/"))
    (AQUI / "prototipo.html").write_text(pagina)


principal()
