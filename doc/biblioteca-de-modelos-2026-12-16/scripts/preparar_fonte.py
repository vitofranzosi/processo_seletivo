"""Monta a fonte de uma extração: o edital e os anexos que a skill precisa ler, num PDF só.

Uso:  python3 preparar_fonte.py <acervo.json> <pasta-de-saida> <area> <numero> <ano> [padrão-de-anexo…]

**Por que unir.** O contrato da importação tem uma `fonte` só, e `origem.pagina` é a página física
dela. No portal do Cefor o cronograma e as fichas de pontuação são PDFs separados do edital: sem
eles a extração sairia sem datas e sem barema. O edital vem primeiro, e os anexos escolhidos na
ordem do portal — é a mesma operação que a equipe já faz à mão (o "mesclado" do 35/2026).

**O manifesto diz o que foi unido**: endereço, resumo SHA-256 e páginas de cada parte, e o resumo do
PDF unido, que é o `fonte.sha256` do arquivo de extração. Os PDFs ficam fora do repositório.

`padrão-de-anexo` é expressão regular sobre o rótulo do portal (sem diferença de caixa); sem nenhum,
entram os anexos rotulados de cronograma.

Requer `curl`, `pdfunite`, `pdfinfo` e `pdftotext` (poppler).
"""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from perfilar_editais import baixar

ESPECIES_DE_ANEXO = ("cronograma", "anexo", "retificacao", "matricula", "outro")


def paginas(arquivo):
    info = subprocess.run(["pdfinfo", str(arquivo)], capture_output=True, text=True).stdout
    achado = re.search(r"Pages:\s+(\d+)", info)
    return int(achado.group(1)) if achado else 0


def sha(arquivo):
    return hashlib.sha256(arquivo.read_bytes()).hexdigest()


def montar(acervo, pasta, area, numero, ano, padroes):
    linha = next(l for l in acervo if l["area_do_portal"] == area and l["numero"] == numero and l["ano"] == ano)
    destino = pasta / f"{numero:03d}-{ano}"
    destino.mkdir(parents=True, exist_ok=True)
    partes = [{"papel": "edital", "rotulo": "Edital", "url": linha["url_do_edital"]}]
    for documento in linha["documentos"]:
        if documento["url"] == linha["url_do_edital"]:
            continue
        if documento["especie"] not in ESPECIES_DE_ANEXO:
            continue
        escolhido = (
            any(re.search(p, documento["rotulo"], re.I) for p in padroes)
            if padroes
            else documento["especie"] == "cronograma" or "cronograma" in documento["rotulo"].lower()
        )
        if escolhido:
            partes.append({"papel": "anexo", "rotulo": documento["rotulo"], "url": documento["url"]})
    arquivos, pagina = [], 1
    for indice, parte in enumerate(partes):
        arquivo = destino / f"parte-{indice}.pdf"
        baixar(parte["url"], arquivo)
        if not arquivo.read_bytes().lstrip()[:5].startswith(b"%PDF"):
            raise SystemExit(f"Não é PDF: {parte['url']}")
        n = paginas(arquivo)
        parte.update({"sha256": sha(arquivo), "paginas": n, "primeira_pagina_na_fonte": pagina})
        pagina += n
        arquivos.append(str(arquivo))
    fonte = destino / "fonte.pdf"
    if len(arquivos) == 1:
        fonte.write_bytes(Path(arquivos[0]).read_bytes())
    else:
        subprocess.run(["pdfunite", *arquivos, str(fonte)], check=True)
    total = paginas(fonte)
    texto = []
    for p in range(1, total + 1):
        saida = subprocess.run(
            ["pdftotext", "-layout", "-f", str(p), "-l", str(p), str(fonte), "-"],
            capture_output=True,
            text=True,
        ).stdout
        texto.append(f"\n===== PÁGINA {p} de {total} (página física da fonte) =====\n{saida}")
    (destino / "fonte.txt").write_text("".join(texto), encoding="utf-8")
    manifesto = {
        "edital": f"{numero}/{ano}",
        "titulo": linha["titulo"],
        "url_da_publicacao": linha["url_da_publicacao"],
        "arquivo": f"edital-{numero:03d}-{ano}-com-anexos.pdf"
        if len(partes) > 1
        else f"edital-{numero:03d}-{ano}.pdf",
        "paginas": total,
        "sha256": sha(fonte),
        "partes": partes,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return manifesto


if __name__ == "__main__":
    acervo = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    manifesto = montar(acervo, Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6:])
    print(json.dumps(manifesto, ensure_ascii=False, indent=1))
