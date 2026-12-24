"""Um servidor de correio de mentira, local e de vida curta (222 e 223).

Mora aqui, e não num `conftest.py`, porque dois diretórios o usam: as verificações da `222`, que
abrem e fecham a conexão sem enviar nada, e a mensagem de teste da `223`, que envia — pela
integração e pela tela. Cada `conftest.py` o importa, para que a fixture tenha um dono só.
"""

import socketserver
import threading

import pytest


class _CorreioFalso(socketserver.ThreadingTCPServer):
    """Um servidor SMTP de mentira, local e de vida curta, que anota o que ouviu.

    Não é o `locmem` do Django de propósito: a verificação de conexão existe para falar com um
    servidor de verdade, e é a conversa que se confere aqui — inclusive que ela **não** traz
    `MAIL`, `RCPT` nem `DATA`.
    """

    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        *,
        aceita_a_conta=True,
        apresenta_se=True,
        aceita_o_remetente=True,
        aceita_o_destinatario=True,
    ):
        self.ouvidos = []
        # O que a mensagem de teste da `223` precisa ver: o envelope e o conteúdo de cada envio.
        self.mensagens = []
        self.aceita_a_conta = aceita_a_conta
        self.apresenta_se = apresenta_se
        self.aceita_o_remetente = aceita_o_remetente
        self.aceita_o_destinatario = aceita_o_destinatario
        super().__init__(("127.0.0.1", 0), _Conversa)

    @property
    def porta(self):
        return self.server_address[1]


class _Conversa(socketserver.StreamRequestHandler):
    def handle(self):
        servidor = self.server
        if not servidor.apresenta_se:
            return
        self.wfile.write(b"220 falso ESMTP\r\n")
        envelope = {"de": "", "para": []}
        for linha in self.rfile:
            texto = linha.decode(errors="replace").strip()
            verbo = texto.split(" ")[0].upper()
            servidor.ouvidos.append(verbo)
            if verbo == "MAIL":
                envelope = {"de": texto.partition(":")[2].split(" ")[0].strip("<>"), "para": []}
                self.wfile.write(
                    b"250 ok\r\n"
                    if servidor.aceita_o_remetente
                    else b"550 remetente recusado pela conta gps-sentinela\r\n"
                )
            elif verbo == "RCPT":
                envelope["para"].append(texto.partition(":")[2].split(" ")[0].strip("<>"))
                self.wfile.write(
                    b"250 ok\r\n"
                    if servidor.aceita_o_destinatario
                    else b"550 destinatario recusado\r\n"
                )
            elif verbo == "DATA":
                self.wfile.write(b"354 pode mandar\r\n")
                conteudo = []
                for parte in self.rfile:
                    if parte.strip() == b".":
                        break
                    conteudo.append(parte.decode(errors="replace"))
                servidor.mensagens.append({**envelope, "conteudo": "".join(conteudo)})
                self.wfile.write(b"250 aceita\r\n")
            elif verbo == "RSET":
                self.wfile.write(b"250 ok\r\n")
            elif verbo == "EHLO":
                self.wfile.write(b"250-falso\r\n250 AUTH PLAIN LOGIN\r\n")
            elif verbo == "AUTH":
                self.wfile.write(
                    b"235 ok\r\n" if servidor.aceita_a_conta else b"535 conta recusada\r\n"
                )
            elif verbo == "QUIT":
                self.wfile.write(b"221 ate logo\r\n")
                return
            else:
                self.wfile.write(b"250 ok\r\n")


@pytest.fixture
def correio_falso(settings):
    """Devolve uma função que sobe o servidor e aponta as settings para ele."""
    servidores = []

    def subir(**opcoes):
        servidor = _CorreioFalso(**opcoes)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        servidores.append(servidor)
        settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
        settings.EMAIL_HOST = "127.0.0.1"
        settings.EMAIL_PORT = servidor.porta
        settings.EMAIL_USE_TLS = False
        settings.EMAIL_HOST_USER = "gps"
        settings.EMAIL_HOST_PASSWORD = "senha-do-correio-sentinela"
        settings.EMAIL_TIMEOUT = 3
        settings.DEFAULT_FROM_EMAIL = "selecao@exemplo.test"
        return servidor

    yield subir
    for servidor in servidores:
        servidor.shutdown()
        servidor.server_close()
