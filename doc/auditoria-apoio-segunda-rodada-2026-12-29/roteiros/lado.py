"""Fotografa as páginas lado a lado. Uso: lado.py <prototipo> <capturas>"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
o, d = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
with sync_playwright() as p:
    b = p.chromium.launch(args=["--allow-file-access-from-files"]); g = b.new_context(viewport={"width": 1900, "height": 760}, device_scale_factor=1).new_page()
    for f in sorted(o.glob("*-lado.html")): g.goto(f.as_uri()); g.wait_for_timeout(200); g.screenshot(path=str(d / (f.stem + ".png")))
    b.close()
