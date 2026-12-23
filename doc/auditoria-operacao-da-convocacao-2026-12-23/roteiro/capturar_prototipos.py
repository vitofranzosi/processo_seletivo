"""Fotografa e mede os protótipos. Uso, em backend/: uv run --extra navegador python ../doc/<pasta>/roteiro/capturar_prototipos.py"""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
medidas = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for arquivo in sorted((RAIZ / "prototipos").glob("[0-9]-*.html")):
        for largura, altura in ((1280, 900), (375, 812), (320, 812)):
            pg = b.new_page(viewport={"width": largura, "height": altura})
            pg.goto(arquivo.as_uri())
            medidas[f"{arquivo.stem}-{largura}"] = pg.evaluate("""() => ({altura: document.documentElement.scrollHeight,
              transborda: document.documentElement.scrollWidth > innerWidth,
              palavras: document.querySelector('main').innerText.trim().split(/\\s+/).length,
              fimDoBotao: (e => e && Math.round(e.getBoundingClientRect().bottom))(document.querySelector('.botao.perigoso'))})""")
            if largura != 320:
                pg.screenshot(path=str(RAIZ / f"capturas/proposta/{arquivo.stem}-{largura}.jpg"), type="jpeg", quality=85, full_page=True)
            pg.close()
    b.close()
print(json.dumps(medidas, indent=0, ensure_ascii=False))
