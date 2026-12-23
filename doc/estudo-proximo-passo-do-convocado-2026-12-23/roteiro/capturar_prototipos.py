"""Fotografa e mede os protótipos. Uso, em backend/: uv run python ../doc/<pasta>/roteiro/capturar_prototipos.py"""

from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
MEDIDA = """() => { const y = s => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().bottom) : null };
  return [document.documentElement.scrollWidth, y('.proximo-passo h2'), y('.orientacao'), y('a.principal')] }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for arquivo in sorted((RAIZ / "prototipos").glob("[0-9]*.html"), key=lambda a: int(a.name.split("-")[0])):
        for w, h in ((1280, 900), (375, 812), (320, 568)):
            pg = b.new_page(viewport={"width": w, "height": h})
            pg.goto(arquivo.as_uri())
            pg.add_style_tag(content=".faixa-do-prototipo{display:none}")
            largura, titulo, campos, acao = pg.evaluate(MEDIDA)
            print(f"{arquivo.stem:24}{w:>5} rola: {'sim' if largura > w else 'não'} · fim do título {titulo} · dos campos {campos} · da ação {acao}")
            if w != 320:
                pg.screenshot(path=str(RAIZ / f"capturas/proposta/{arquivo.stem}-{w}.jpg"), full_page=True, type="jpeg", quality=78)
            pg.close()
    b.close()
