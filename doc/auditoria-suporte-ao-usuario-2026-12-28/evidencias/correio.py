"""Correio de mentira da auditoria de suporte: aceita, recusa por domínio e anota tudo.

Regras, pelo domínio do destinatário:
  @rejeitado.test   -> 550 5.1.1 no RCPT (caixa inexistente, recusa definitiva)
  @caixacheia.test  -> 452 4.2.2 no RCPT (recusa temporária)
  qualquer outro    -> 250 (aceito). Aceito não é entregue: @gmial.com é aceito e some.
O arquivo `modo` ao lado muda o comportamento sem reiniciar: `normal` ou `fora` (derruba a conexão).
"""

import base64
import email
import email.policy
import json
import socketserver
import sys
import time
from pathlib import Path

PASTA = Path(__file__).parent
CAIXA = PASTA / "caixa.jsonl"
MODO = PASTA / "modo"
REGRAS = PASTA / "regras.json"


def regra_para(endereco):
    """`regras.json`: {"550": [enderecos], "452": [enderecos]} - recusa por endereco, sem reiniciar."""
    try:
        regras = json.loads(REGRAS.read_text())
    except (FileNotFoundError, ValueError):
        return None
    for codigo, enderecos in regras.items():
        if endereco in enderecos:
            return codigo
    return None


def modo():
    try:
        return MODO.read_text().strip() or "normal"
    except FileNotFoundError:
        return "normal"


class Conversa(socketserver.StreamRequestHandler):
    def responde(self, texto):
        self.wfile.write(texto.encode() + b"\r\n")

    def handle(self):
        if modo() == "fora":
            return
        self.responde("220 correio-de-mentira ESMTP")
        de, para, recusados = "", [], []
        for linha in self.rfile:
            texto = linha.decode(errors="replace").rstrip("\r\n")
            verbo = texto.split(" ")[0].upper()
            if verbo in ("EHLO", "HELO"):
                self.responde("250 correio-de-mentira")
            elif verbo == "MAIL":
                de, para, recusados = texto.partition(":")[2].split(" ")[0].strip("<>"), [], []
                self.responde("250 2.1.0 Ok")
            elif verbo == "RCPT":
                endereco = texto.partition(":")[2].strip().strip("<>")
                if endereco.endswith("@rejeitado.test") or regra_para(endereco) == "550":
                    recusados.append((endereco, "550 5.1.1"))
                    self.responde(f"550 5.1.1 <{endereco}>: caixa inexistente")
                elif endereco.endswith("@caixacheia.test") or regra_para(endereco) == "452":
                    recusados.append((endereco, "452 4.2.2"))
                    self.responde(f"452 4.2.2 <{endereco}>: caixa cheia, tente mais tarde")
                else:
                    para.append(endereco)
                    self.responde("250 2.1.5 Ok")
                if recusados:
                    anota({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), "de": de,
                           "recusado": recusados[-1][0], "resposta": recusados[-1][1]})
            elif verbo == "DATA":
                if not para:
                    self.responde("554 5.5.1 sem destinatario valido")
                    continue
                self.responde("354 fim com <CRLF>.<CRLF>")
                corpo = []
                for parte in self.rfile:
                    if parte in (b".\r\n", b".\n"):
                        break
                    corpo.append(parte)
                bruto = b"".join(corpo)
                msg = email.message_from_bytes(bruto, policy=email.policy.default)
                texto_plano = msg.get_body(preferencelist=("plain",))
                anota({
                    "quando": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "de": de, "para": para,
                    "assunto": str(msg["Subject"]),
                    "message_id": str(msg["Message-ID"]),
                    "cabecalhos": {k: str(v) for k, v in msg.items()
                                   if k.lower() not in ("subject", "message-id")},
                    "texto": texto_plano.get_content() if texto_plano else "",
                    "anexos": [p.get_filename() for p in msg.iter_attachments()],
                    "bruto_b64": base64.b64encode(bruto).decode() if len(bruto) < 20000 else None,
                })
                self.responde("250 2.0.0 Ok: aceito para entrega")
            elif verbo == "RSET":
                self.responde("250 Ok")
            elif verbo == "NOOP":
                self.responde("250 Ok")
            elif verbo == "QUIT":
                self.responde("221 Tchau")
                return
            else:
                self.responde("502 comando desconhecido")


def anota(registro):
    with CAIXA.open("a") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


class Servidor(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8425
    with Servidor(("127.0.0.1", porta), Conversa) as servidor:
        print(f"correio de mentira em 127.0.0.1:{porta}", flush=True)
        servidor.serve_forever()
