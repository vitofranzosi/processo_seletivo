"""Renderiza as maquetes a 375 px e a 1280 px. Uso: uv --directory backend run python <este arquivo>."""
import pathlib

from playwright.sync_api import sync_playwright

PASTA = pathlib.Path(__file__).resolve().parent
with sync_playwright() as p:
    navegador = p.chromium.launch()
    for arquivo in sorted(PASTA.glob("*-depois.html")):
        for nome, vp in (("375", {"width": 375, "height": 812}), ("1280", {"width": 1280, "height": 900})):
            pagina = navegador.new_page(viewport=vp)
            pagina.goto(arquivo.as_uri())
            pagina.screenshot(path=str(PASTA / f"{arquivo.stem}-{nome}.png"), full_page=True)
            print(arquivo.stem, nome, pagina.evaluate("document.documentElement.scrollWidth"))
            pagina.close()
    navegador.close()
