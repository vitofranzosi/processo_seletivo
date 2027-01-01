"""A câmera desliga em todo caminho? Disparo manual, cancelar, sair da página, cancelar antes de abrir, trocar por foto."""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ESPIAR = """() => { window.faixas = []; const m = navigator.mediaDevices, abrir = m.getUserMedia.bind(m);
 m.getUserMedia = async (c) => { if (window.demora) await new Promise((r) => setTimeout(r, window.demora)); const s = await abrir(c); faixas.push(...s.getTracks()); return s } }"""


def nova(contexto):
    pg = contexto.new_page()
    pg.goto("http://localhost:8790/")
    pg.evaluate(ESPIAR)
    return pg


def dizer(pg, nome, ok=True):
    pg.wait_for_timeout(400)
    vivas = pg.evaluate("faixas.filter((f) => f.readyState === 'live').length")
    abertas = pg.evaluate("faixas.length")
    print(
        "ok  " if ok and vivas == 0 and abertas else "FALHOU",
        nome,
        f"| câmeras abertas {abertas}, ainda ligadas {vivas}",
    )


with sync_playwright() as p:
    video = Path("videos/historico__mao-tremula.mjpeg").resolve()
    b = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"),
        args=[
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream",
            f"--use-file-for-fake-video-capture={video}",
        ],
    )
    cx = b.new_context(viewport={"width": 390, "height": 780}, permissions=["camera"])
    pg = nova(cx)
    pg.click("#digitalizar")
    pg.wait_for_timeout(4200)
    pg.dblclick("#disparar")
    pg.wait_for_selector("[data-tela=conferir]:not([hidden])")
    dizer(pg, "disparo manual, com toque duplo")
    pg.click("#aceitar")
    dizer(pg, "uma página só", pg.text_content("#titulo-paginas") == "1 página")
    pg = nova(cx)
    pg.click("#digitalizar")
    pg.wait_for_timeout(1500)
    pg.click("#cancelar-camera")
    dizer(pg, "cancelar", pg.is_visible("#digitalizar"))
    pg = nova(cx)
    pg.evaluate("window.demora = 1200")
    pg.click("#digitalizar")
    pg.click("#cancelar-camera")
    pg.wait_for_timeout(1800)
    dizer(pg, "cancelar antes de a câmera abrir", pg.is_hidden("#camera"))
    pg = nova(cx)
    pg.click("#digitalizar")
    pg.wait_for_timeout(1500)
    pg.keyboard.press("Escape")
    dizer(pg, "Esc", pg.is_hidden("#camera"))
    pg = nova(cx)
    pg.click("#digitalizar")
    pg.wait_for_timeout(1500)
    pg.evaluate(
        "Object.defineProperty(document, 'hidden', {get: () => true}); document.dispatchEvent(new Event('visibilitychange'))"
    )
    dizer(pg, "trocar de aplicativo", "desligada" in pg.text_content("#recado"))
    pg = nova(cx)
    pg.click("#digitalizar")
    pg.wait_for_timeout(1500)
    with pg.expect_file_chooser():
        pg.click("#outra-camera")
    dizer(pg, "usar foto")
    b.close()
