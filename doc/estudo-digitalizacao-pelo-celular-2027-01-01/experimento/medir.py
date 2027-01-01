"""Roda as alternativas A, B e C sobre um conjunto de fotos, no trabalhador do protótipo e sob a política do portal.
uso: medir.py <conjunto> [chromium|webkit] [parte/partes]"""

import os
import json, sys, threading, importlib.util
from pathlib import Path
from playwright.sync_api import sync_playwright

P = Path(sys.argv[1])
nav = sys.argv[2] if len(sys.argv) > 2 else "chromium"
k, n = map(int, (sys.argv[3] if len(sys.argv) > 3 else "0/1").split("/"))
D = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("servir", D / "servir.py")
m = importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)
fotos = P.resolve()
saida = Path(f"saida-{P.name}-{nav}")
saida.mkdir(exist_ok=True)


class Pg(m.Pagina):
    def translate_path(self, path):
        if path.startswith("/fotos/"):
            return str(fotos / path[7:])
        return super().translate_path(path)

    def do_GET(self):
        if self.path == "/medir.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<!doctype html><title>m</title>")
            return
        super().do_GET()


srv = m.Servidor(("127.0.0.1", 0), Pg)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}"
RODAR = """async ([arq, larguras]) => {
 if (!window.T) { const w = new Worker('/trabalhador.js', {type:'module'}); let i = 0; const e = new Map(); w.onmessage = m => { const [ok, no] = e.get(m.data.id); e.delete(m.data.id); m.data.erro ? no(new Error(m.data.erro)) : ok(m.data.r) };
   window.T = (acao, dados) => new Promise((ok, no) => { e.set(++i, [ok, no]); w.postMessage({id:i, acao, dados}) }); await T('preparar', {modelo: await (await fetch('/bibliotecas/doccornernet_lean.bin')).arrayBuffer()}); }
 const b64 = u => new Promise(r => { const f = new FileReader(); f.onload = () => r(f.result.split(',')[1]); f.readAsDataURL(new Blob([u])) });
 const foto = await (await fetch(arq)).blob(); const s = {};
 const um = async (nome, foto) => { const a = await T('achar', {foto}); const o = {achar: a}; { const p = await T('pagina', {foto, cantos: a.cantos}); o.pagina = {...p, jpeg: await b64(p.jpeg)}; if (nome === 'B') { const c = await T('pagina', {foto, cantos: a.cantos, claro: false}); o.crua = {...c, jpeg: await b64(c.jpeg)} } } s[nome] = o };
 const a = await T('pagina', {foto}); s.A = {pagina: {...a, jpeg: await b64(a.jpeg)}}; const g = await T('pagina', {foto, lado: 3000}); s.A3000 = {pagina: {...g, jpeg: await b64(g.jpeg)}};
 await um('B', foto);
 for (const l of larguras) { const bmp = await createImageBitmap(foto); const c = document.createElement('canvas'); c.width = l; c.height = Math.round(l * bmp.height / bmp.width); const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(bmp, 0, 0, c.width, c.height); bmp.close();
   await um('C' + l, await new Promise(r => c.toBlob(r, 'image/jpeg', .92))); }
 return s }"""
import base64

v = json.load(open(P / "verdade.json"))
res = {}
with sync_playwright() as p:
    b = (
        p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        if nav == "chromium"
        else p.webkit.launch()
    )
    pg = b.new_page()
    pg.on("console", lambda c: print(c.text) if c.type == "error" else None)
    pg.goto(url + "/medir.html")
    for nome in list(v)[k::n]:
        r = pg.evaluate(RODAR, [f"/fotos/{nome}.jpg", [1080, 1440, 2160]])
        for alt, o in r.items():
            for parte in ("pagina", "crua"):
                if parte in o:
                    (saida / f"{nome}@{alt}{'' if parte == 'pagina' else '-crua'}.jpg").write_bytes(
                        base64.b64decode(o[parte].pop("jpeg"))
                    )
        res[nome] = r
    print(b.version)
    b.close()
(saida / f"r{k}.json").write_text(json.dumps(res))
