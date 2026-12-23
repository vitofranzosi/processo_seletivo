"""Fotografa os protótipos e mede a primeira tela. Uso, em backend/: uv run python ../doc/<pasta>/roteiro/capturar_prototipos.py <saida>"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

PASTA = Path(__file__).resolve().parents[1] / "prototipos"
SAIDA = Path(sys.argv[1])
SAIDA.mkdir(parents=True, exist_ok=True)
MEDIDA = """() => { const a = document.querySelector('a.principal, a[style*="display"]');
  return [document.documentElement.scrollWidth, a ? Math.round(a.getBoundingClientRect().bottom) : null] }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for arquivo in sorted(PASTA.glob("*.html")):
        if arquivo.stem == "index":
            continue
        for rotulo, w, h in (("1280", 1280, 900), ("375", 375, 812), ("320", 320, 568)):
            pg = b.new_page(viewport={"width": 720 if "email" in arquivo.stem and w == 1280 else w, "height": h})
            pg.goto(arquivo.as_uri())
            rolagem, fim = pg.evaluate(MEDIDA)
            print(f"{arquivo.stem:28} {rotulo:>5} largura do documento {rolagem} · fim da ação {fim}")
            if rotulo != "320":
                pg.screenshot(path=str(SAIDA / f"{arquivo.stem}-{rotulo}.png"), full_page=True)
            pg.close()
    b.close()
