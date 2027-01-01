"""De quem é a permissão de compilar WebAssembly: da página ou do trabalhador? uso: politica.py chromium|webkit

A página leva sempre a política do portal, que recusa. O que varia é o cabeçalho do arquivo do trabalhador."""

import http.server
import os
import sys
import threading

from playwright.sync_api import sync_playwright

COMPILAR = "try { await WebAssembly.compile(new Uint8Array([0,97,115,109,1,0,0,0])); r = 'compila' } catch { r = 'recusa' }"
TRABALHADOR = f"onmessage = async () => {{ let r; {COMPILAR} postMessage(r) }}"
PERGUNTAR = """() => new Promise((r) => { const w = new Worker('/w.js', {type: 'module'});
 w.onmessage = (m) => r(m.data); w.onerror = () => r('não abriu'); w.postMessage(1) })"""


class Servidor(http.server.BaseHTTPRequestHandler):
    politica = None

    def log_message(self, *args):
        pass

    def do_GET(self):
        script = self.path.endswith(".js")
        politica = self.politica if script else "default-src 'self'; script-src 'self'"
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript" if script else "text/html")
        if politica:
            self.send_header("Content-Security-Policy", politica)
        self.end_headers()
        self.wfile.write(TRABALHADOR.encode() if script else b"<!doctype html>")


with sync_playwright() as p:
    webkit = sys.argv[1] == "webkit"
    b = (
        p.webkit.launch()
        if webkit
        else p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
    )
    for nome, politica in (
        ("sem cabeçalho", None),
        ("com script-src 'self'", "script-src 'self'"),
        ("com 'wasm-unsafe-eval'", "script-src 'self' 'wasm-unsafe-eval'"),
    ):
        classe = type("Pagina", (Servidor,), {"politica": politica})
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), classe)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        pagina = b.new_page()
        pagina.goto(f"http://127.0.0.1:{s.server_port}/")
        na_pagina = pagina.evaluate(f"async () => {{ let r; {COMPILAR} return r }}")
        print(
            f"{sys.argv[1]}: página {na_pagina} | trabalhador {nome}: {pagina.evaluate(PERGUNTAR)}"
        )
    b.close()
