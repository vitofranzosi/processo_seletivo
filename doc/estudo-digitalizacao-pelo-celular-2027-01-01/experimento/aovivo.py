"""Alternativa C de ponta a ponta, pela tela do protótipo, com o vídeo no lugar da câmera (Chromium)."""

import os
import json, sys, time, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright


def um(nome, limite=16, lento=1, fotos=None):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(
            executable_path=os.environ.get("CHROMIUM"),
            args=[
                "--use-fake-ui-for-media-stream",
                "--use-fake-device-for-media-stream",
                f"--use-file-for-fake-video-capture={Path('videos').resolve()}/{nome}.mjpeg",
            ],
        )
        cx = b.new_context(
            viewport={"width": 390, "height": 780},
            device_scale_factor=2,
            has_touch=True,
            is_mobile=True,
            permissions=["camera"],
        )
        pg = cx.new_page()
        erros = []
        pg.on("console", lambda c: erros.append(c.text) if c.type == "error" else None)
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.goto("http://localhost:8790/")
        if lento > 1:
            cx.new_cdp_session(pg).send("Emulation.setCPUThrottlingRate", {"rate": lento})
        frases = []
        pg.expose_function("anotar", lambda t: frases.append([round(time.time() - ini, 1), t]))
        pg.evaluate(
            "() => new MutationObserver(() => anotar(document.getElementById('orientacao').textContent)).observe(document.getElementById('orientacao'), {childList: true, characterData: true, subtree: true})"
        )
        ini = time.time()
        pg.click("#digitalizar")
        fez = None
        if fotos:
            time.sleep(4.3)
            pg.screenshot(path=f"{fotos}-aovivo.png")
        try:
            pg.wait_for_selector("[data-tela=conferir]:not([hidden])", timeout=limite * 1000)
            fez = round(time.time() - ini, 1)
        except Exception:
            pass
        r = {"video": nome, "capturou": fez, "frases": frases, "erros": erros}
        if fez:
            if fotos:
                pg.wait_for_timeout(300)
                pg.screenshot(path=f"{fotos}-conferir.png", full_page=True)
            r["alertas"] = pg.locator("#alertas p").all_text_contents()
            r["camera_desligada"] = pg.evaluate(
                "() => document.getElementById('video').srcObject === null"
            )
            pg.click("#aceitar")
            pg.wait_for_selector("[data-tela=paginas]:not([hidden])")
            if fotos:
                pg.screenshot(path=f"{fotos}-paginas.png", full_page=True)
            pg.click("#concluir")
            pg.wait_for_selector("[data-tela=pronto]:not([hidden])")
            r["medidas"] = json.loads(pg.text_content("#medidas"))
            if fotos:
                pg.screenshot(path=f"{fotos}-pronto.png", full_page=True)
            pdf = (
                pg.evaluate(
                    "async () => Array.from(new Uint8Array(await (await new Promise(r => { const x = new XMLHttpRequest(); r(null) }), new ArrayBuffer(0))))"
                )
                if False
                else None
            )
        b.close()
        return r


if __name__ == "__main__":
    vs = sorted(f.stem for f in Path("videos").glob("*.mjpeg"))
    k, n = map(int, sys.argv[1].split("/"))
    json.dump([um(v) for v in vs[k::n]], open(f"aovivo-{k}.json", "w"), ensure_ascii=False)
