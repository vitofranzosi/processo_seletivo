"""Fotografa o protótipo (atual e proposta) na primeira dobra de 1366x768. Uso: fotos.py <prototipo> <capturas>"""
import sys, json
from pathlib import Path
from playwright.sync_api import sync_playwright
o, d = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_context(viewport={"width": 1366, "height": 768}).new_page(); erros = []; g.on("console", lambda m: m.type == "error" and erros.append(m.text))
    for f in sorted(o.glob("*.html")):
        if f.stem.endswith("-lado"): continue
        g.goto(f.as_uri()); g.screenshot(path=str(d / (f.stem + ".png")))
        m = g.evaluate("()=>[document.documentElement.scrollHeight, document.documentElement.scrollWidth, Math.round(document.querySelector('.diga,.inscricao-no-apoio')?.getBoundingClientRect().top||0), Math.round(document.querySelector('.diga')?.getBoundingClientRect().bottom||0)]")
        print(f.stem, "altura", m[0], "largura", m[1], "topo do conteúdo", m[2], "fim do que dizer", m[3])
    g.set_viewport_size({"width": 375, "height": 800}); 
    for n in ("alice-c12", "marina"): g.goto((o / f"{n}.html").as_uri()); print(n, "375px: largura", g.evaluate("document.documentElement.scrollWidth"))
    print("erros no console:", erros[:3]); b.close()
