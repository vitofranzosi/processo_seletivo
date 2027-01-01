import os
import json, sys, threading, http.server, functools, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright

conj, motor, browser = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "chromium")
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=".")
H.func.log_message = lambda *a: None
H.func.extensions_map = {
    **H.func.extensions_map,
    ".cjs": "text/javascript",
    ".mjs": "text/javascript",
}
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}"
JS = {
    "classico": "async c => { const r = await S.scanDocument(c, {}); return r.corners ? [r.corners, r.confidence, r.isValid] : null }",
    "ml": "async c => { const r = await S.scanDocument(c, {detector:'ml', ml:{modelUrl:'/npm/x-scanic-ml/package/dist/doccornernet_lean.bin', minScore:0}}); return r.corners ? [r.corners, r.score, r.score>.5] : null }",
    "jscanify": """async c => { const m = cv.imread(c); const s = new jscanify(); const k = s.findPaperContour(m); if (!k) { m.delete(); return null } const q = s.getCornerPoints(k, m); m.delete(); k.delete();
   if (!q.topLeftCorner || !q.topRightCorner || !q.bottomRightCorner || !q.bottomLeftCorner) return null; return [{topLeft:q.topLeftCorner,topRight:q.topRightCorner,bottomRight:q.bottomRightCorner,bottomLeft:q.bottomLeftCorner}, 1, true] }""",
}[motor]
v = json.load(open(f"{conj}/verdade.json"))
res = {}
with sync_playwright() as p:
    b = (
        p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        if browser == "chromium"
        else p.webkit.launch()
    )
    pg = b.new_page()
    pg.goto(url + "/vazia.html")
    pg.on("pageerror", lambda e: print("erro", e))
    if motor == "jscanify":
        pg.add_script_tag(url="/npm/x-jscanify-1.4.3/package/src/opencv.js")
        pg.wait_for_function("() => !!(window.cv && (cv.Mat || cv.then))", timeout=60000)
        pg.evaluate(
            "async () => { if (cv.then) window.cv = await new Promise(r => cv.then(m => { delete m.then; r({m}) })).then(x => x.m) }"
        )
        pg.add_script_tag(url="/npm/x-jscanify-1.4.3/package/src/jscanify.js")
    else:
        pg.evaluate(
            "async () => { window.S = await import('/npm/x-scanic-2.0.0/package/dist/scanic.js') }"
        )
    for n in v:
        res[n] = pg.evaluate(
            """async ([n, f]) => { const bmp = await createImageBitmap(await (await fetch(n)).blob()); const e = 1024 / Math.max(bmp.width, bmp.height);
          const c = document.createElement('canvas'); c.width = bmp.width * e; c.height = bmp.height * e; const x = c.getContext('2d', {willReadFrequently:true}); x.imageSmoothingQuality='high'; x.drawImage(bmp, 0, 0, c.width, c.height); bmp.close();
          const t = performance.now(); let r = null, erro; try { r = await eval(f)(c) } catch (e) { erro = String(e) } const ms = performance.now() - t;
          return {ms, erro, conf: r && r[1], valido: r && r[2], quad: r && ['topLeft','topRight','bottomRight','bottomLeft'].map(k => [r[0][k].x / c.width, r[0][k].y / c.height])} }""",
            [f"/{conj}/{n}.jpg", JS],
        )
    b.close()
json.dump(res, open(f"det-{conj}-{motor}-{browser}.json", "w"))
