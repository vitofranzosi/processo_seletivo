"""Um ifes-ads de mentira, que segue o contrato v1, num servidor HTTP local de verdade (210).

**Servidor, e não `mock` do `urllib`**, porque o que se prova mora no fio: o corpo assinado byte a
byte, os cabeçalhos, o tempo limite que corta a conexão e a resposta lida do socket. É a forma dos
testes da loteria e da inferência.

**Ele confere como a H17 confere**: janela de horário e assinatura antes de tudo, e `id_evento`
repetido como `ja_recebido`. O caso que quer outra resposta a enfileira em `respostas`; o que quer
um ifes-ads lento põe `atraso` acima do tempo limite da configuração.
"""

import hashlib
import hmac
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

JANELA_SEGUNDOS = 300


class ServidorDoContrato:
    def __init__(self, segredo):
        self.segredo = segredo
        self.recebidos = []
        self.cabecalhos = []
        self.respostas = []
        self.atraso = 0.0
        self._vistos = set()
        self._servidor = None
        self._thread = None

    @property
    def url(self):
        host, porta = self._servidor.server_address[:2]
        return f"http://{host}:{porta}/api/v1/processo-seletivo/eventos/"

    def tipos(self):
        return [corpo["tipo"] for corpo in self.recebidos]

    def responder(self, *respostas):
        """Enfileira `(codigo, corpo)`: as próximas requisições respondem isso, na ordem."""
        self.respostas.extend(respostas)

    def _autentica(self, timestamp, assinatura, corpo):
        try:
            instante = int(timestamp or "")
        except ValueError:
            return "assinatura_invalida"
        if abs(time.time() - instante) > JANELA_SEGUNDOS:
            return "horario_fora_da_janela"
        esperada = (
            "v1="
            + hmac.new(
                self.segredo, str(instante).encode("ascii") + b"." + corpo, hashlib.sha256
            ).hexdigest()
        )
        return None if hmac.compare_digest(esperada, assinatura or "") else "assinatura_invalida"

    def _atender(self, cabecalhos, corpo):
        falha = self._autentica(
            cabecalhos.get("X-IfesAds-Timestamp"), cabecalhos.get("X-IfesAds-Assinatura"), corpo
        )
        if falha:
            return 401, {"erro": falha}
        dados = json.loads(corpo.decode("utf-8"))
        self.recebidos.append(dados)
        # A mensagem do `http.server`, que lê o nome sem diferenciar maiúsculas, como o Django lá:
        # o `urllib` normaliza `X-IfesAds-Cliente` para `X-ifesads-cliente`, e o HTTP não distingue.
        self.cabecalhos.append(cabecalhos)
        if self.respostas:
            return self.respostas.pop(0)
        if dados["id_evento"] in self._vistos:
            return 200, {"situacao": "ja_recebido"}
        self._vistos.add(dados["id_evento"])
        return 202, {"situacao": "aceito"}

    def iniciar(self):
        dono = self

        class Atendente(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802 — o nome é o do `http.server`
                corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                codigo, resposta = dono._atender(self.headers, corpo)
                if dono.atraso:
                    time.sleep(dono.atraso)
                bruto = resposta if isinstance(resposta, bytes) else json.dumps(resposta).encode()
                try:
                    self.send_response(codigo)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(bruto)))
                    if 300 <= codigo < 400:
                        self.send_header("Location", "http://127.0.0.1:1/outro/")
                    self.end_headers()
                    self.wfile.write(bruto)
                except (BrokenPipeError, ConnectionResetError):
                    # O cliente desistiu pelo tempo limite: é o que o caso queria provocar.
                    pass

            def log_message(self, *args):
                pass

        self._servidor = ThreadingHTTPServer(("127.0.0.1", 0), Atendente)
        self._servidor.daemon_threads = True
        self._thread = threading.Thread(target=self._servidor.serve_forever, daemon=True)
        self._thread.start()
        return self

    def parar(self):
        self._servidor.shutdown()
        self._servidor.server_close()
        self._thread.join()


def porta_fechada():
    """Um endereço em que ninguém escuta: a conexão é recusada na hora."""
    import socket

    with socket.socket() as sonda:
        sonda.bind(("127.0.0.1", 0))
        porta = sonda.getsockname()[1]
    return f"http://127.0.0.1:{porta}/api/v1/processo-seletivo/eventos/"
