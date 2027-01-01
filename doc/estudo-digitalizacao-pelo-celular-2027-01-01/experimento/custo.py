"""Tempo no processador reduzido e memória do processo. uso: custo.py"""

import os
import subprocess, threading, time, json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

im = Image.open("fotos-a/historico__boa.jpg")
im.resize((6000, 8000)).save("f48.jpg", quality=92)
im.save("f12.jpg", quality=92)
JS = """async ([u, so]) => { const foto = await (await fetch(u)).blob(); const w = new Worker('/trabalhador.js', {type:'module'}); let i = 0; const T = (acao, dados) => new Promise((ok, no) => { w.onmessage = m => m.data.erro ? no(new Error(m.data.erro)) : ok(m.data.r); w.postMessage({id: ++i, acao, dados}) });
 const a = performance.now(); await T('preparar', {modelo: await (await fetch('/bibliotecas/doccornernet_lean.bin')).arrayBuffer()}); const b = performance.now(); const r = so ? {ms: 0} : await T('achar', {foto}); const p = await T('pagina', {foto, cantos: r.cantos}); const c = performance.now(); const q = []; for (let k = 0; k < 12; k++) { const im = await createImageBitmap(foto, {resizeWidth: 360, resizeHeight: 480}); q.push((await T('quadro', {imagem: im})).ms) } w.terminate(); return {preparo: b - a, achar: r.ms, pagina: p.ms, total: c - b, quadro: q.sort((x, y) => x - y)[6]} }"""


def lento():
    """No macOS, `taskpolicy -b` prende o navegador aos núcleos econômicos."""
    a = Path("lento.sh")
    a.write_text(f'#!/bin/sh\nexec /usr/sbin/taskpolicy -b "{os.environ["CHROMIUM"]}" "$@"\n')
    a.chmod(0o755)
    return str(a.resolve())


def rss(pids):
    o = subprocess.run(["ps", "-axo", "pid,rss,command"], capture_output=True, text=True).stdout
    return (
        max(
            [
                int(l.split()[1])
                for l in o.splitlines()
                if "chrome-headless-shell" in l
                and "type=renderer" in l
                and l.split()[0] not in pids
            ]
            or [0]
        )
        / 1024
    )


with sync_playwright() as p:
    for prefixo in ([], ["lento"]):
        ab = lambda: p.chromium.launch(
            executable_path=lento() if prefixo else os.environ.get("CHROMIUM")
        )
        for f, so in (("f12.jpg", True), ("f12.jpg", False), ("f48.jpg", True), ("f48.jpg", False)):
            b = ab()
            pg = b.new_page()
            pg.route("**/" + f, (lambda g: lambda r: r.fulfill(path=g))(f))
            pg.goto("http://localhost:8790/")
            pico = [rss([])]
            base = pico[0]
            fim = []
            t = threading.Thread(
                daemon=True,
                target=lambda: [
                    (pico.append(rss([])), time.sleep(0.02)) for _ in iter(lambda: not fim, False)
                ],
            )
            t.start()
            r = pg.evaluate(JS, ["/" + f, so])
            fim.append(1)
            t.join()
            print(
                "núcleos econômicos" if prefixo else "normal",
                "A" if so else "B",
                f,
                {k: round(x) for k, x in r.items()},
                f"memória do processo {base:.0f} -> pico {max(pico):.0f} MB",
            )
            b.close()
