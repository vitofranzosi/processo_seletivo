#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["segno>=1.6"]
# ///
"""Abre o protótipo da digitalização, neste computador ou no celular da mesma rede Wi-Fi.

    uv run servir.py            só neste computador: http://localhost:8790
    uv run servir.py --celular  na rede Wi-Fi, por HTTPS, com QR Code no terminal

Na primeira vez baixa o `scanic` (MIT) do npm e confere o resumo de cada pacote. Serve só a pasta do
protótipo, só leitura: não há para onde enviar arquivo. Ctrl+C encerra.
"""

import argparse
import base64
import hashlib
import http.server
import io
import ipaddress
import socket
import ssl
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent / "prototipo"
BIBLIOTECAS = RAIZ / "bibliotecas"
PACOTES = {
    "https://registry.npmjs.org/scanic/-/scanic-2.0.0.tgz": (
        "sha512-pO9P7qam+jDyu7pyyrWiT2IAqLHn9C0SZy2qZ8tTBSfoqrJAzr0hAyV8BYlMuJFQY8HWO3OyCFbd3aipGkwBjw==",
        [
            "LICENSE",
            "dist/scanic.js",
            "dist/scanic-mlDetector.js",
            "dist/scanic-wasm_nn_st_simd_base64.js",
            "dist/scanic-wasm_nn_st_relaxed_base64.js",
            "dist/scanic-wasm_nn_mt_relaxed_base64.js",
        ],
    ),
    "https://registry.npmjs.org/scanic-ml/-/scanic-ml-0.3.0.tgz": (
        "sha512-p93nxwG1HLV0Be9awm7qsBMD5neTSBvA3UIk+hr7n6M872hIyj/w8OoILcX72DRBFOy0Nn3cePwZ720CUu0ohQ==",
        ["dist/doccornernet_lean.bin"],
    ),
}
# A política do portal, sem mudança (`shared/politica_de_conteudo.py`). O trabalhador leva a dele: só
# nele se compila WebAssembly, e a página continua sem essa permissão. E dele nada sai pela rede:
# `default-src 'none'` vale também para `connect-src`.
POLITICA = "; ".join(
    f"{d} 'self'"
    for d in (
        "default-src script-src style-src img-src font-src connect-src object-src frame-src"
        " base-uri form-action"
    ).split()
)
POLITICA_DO_TRABALHADOR = "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'"


def baixar():
    for endereco, (resumo, arquivos) in PACOTES.items():
        # A marca sai por último: download interrompido não passa por pronto.
        marca = BIBLIOTECAS / f"{endereco.rsplit('/', 1)[1]}.conferido"
        if marca.exists() and marca.read_text() == resumo:
            continue
        print("Baixando", endereco)
        with urllib.request.urlopen(endereco, timeout=60) as resposta:
            pacote = resposta.read()
        if "sha512-" + base64.b64encode(hashlib.sha512(pacote).digest()).decode() != resumo:
            raise SystemExit(f"O pacote não é o esperado, e não foi usado: {endereco}")
        BIBLIOTECAS.mkdir(exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(pacote)) as tar:
            for arquivo in arquivos:
                conteudo = tar.extractfile(f"package/{arquivo}").read()
                (BIBLIOTECAS / Path(arquivo).name).write_bytes(conteudo)
        marca.write_text(resumo)


class Pagina(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".bin": "application/octet-stream",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(RAIZ), **kwargs)

    def end_headers(self):
        caminho = self.path.split("?")[0]
        if caminho.endswith("/trabalhador.js"):
            self.send_header("Content-Security-Policy", POLITICA_DO_TRABALHADOR)
        elif caminho.endswith(("/", ".html")):
            self.send_header("Content-Security-Policy", POLITICA)
            self.send_header("Permissions-Policy", "camera=(self), microphone=()")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *args):
        pass


def endereco_na_rede():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))  # endereço de documentação: nada é enviado
        ip = s.getsockname()[0]
    if not ipaddress.ip_address(ip).is_private:
        raise SystemExit(f"{ip} não é de rede particular. Use o Wi-Fi de casa ou do trabalho.")
    return ip


def certificado(ip, pasta):
    """Um certificado só para esta execução. O celular avisa que não o conhece, e é verdade."""
    chave, cert = pasta / "chave.pem", pasta / "cert.pem"
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "7"]
        + ["-subj", "/CN=prototipo", "-addext", f"subjectAltName=IP:{ip}"]
        + ["-addext", "basicConstraints=critical,CA:FALSE"]
        + ["-addext", "extendedKeyUsage=serverAuth", "-keyout", chave, "-out", cert],
        check=True,
        capture_output=True,
    )
    contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    contexto.load_cert_chain(cert, chave)
    resumo = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest().upper()
    return contexto, " ".join(resumo[i : i + 4] for i in range(0, 64, 4))


class Servidor(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # o celular que recusa o certificado derruba a conexão, e isso não é defeito


def main():
    opcoes = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    opcoes.add_argument("--celular", action="store_true", help="abre na rede Wi-Fi, por HTTPS")
    opcoes.add_argument("--porta", type=int, default=8790)
    escolha = opcoes.parse_args()
    baixar()
    if not escolha.celular:
        print(f"http://localhost:{escolha.porta}  (Ctrl+C encerra)", flush=True)
        Servidor(("127.0.0.1", escolha.porta), Pagina).serve_forever()
    ip = endereco_na_rede()
    with tempfile.TemporaryDirectory() as pasta:
        contexto, impressao = certificado(ip, Path(pasta))
        servidor = Servidor((ip, escolha.porta), Pagina)
    servidor.socket = contexto.wrap_socket(
        servidor.socket, server_side=True, do_handshake_on_connect=False
    )
    import segno

    endereco = f"https://{ip}:{escolha.porta}/"
    segno.make(endereco).terminal(compact=True)
    print(f"{endereco}\nO celular precisa estar no mesmo Wi-Fi. Ctrl+C encerra.")
    print(f"Certificado desta execução (SHA-256): {impressao}", flush=True)
    servidor.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
