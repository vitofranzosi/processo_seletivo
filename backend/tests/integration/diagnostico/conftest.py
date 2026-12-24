"""O que os testes do diagnóstico compartilham: o contexto de uma sonda e um correio falso (222)."""

import socketserver
import threading
import time

import pytest
from django.db import connection
from django.utils import timezone

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.sondas.base import Contexto

# A fixture que troca para o papel de runtime, vista por todos os casos deste diretório.
from tests.fixtures.papel_de_producao import como_producao  # noqa: E402, F401

so_no_postgresql = pytest.mark.skipif(
    connection.vendor != "postgresql", reason="a verificação lê o catálogo do PostgreSQL"
)


def contexto(*, agora=None, conjunto=nomes.COMPLETA, segundos=5.0):
    return Contexto(
        agora=agora or timezone.now(), conjunto=conjunto, prazo=time.monotonic() + segundos
    )


class _CorreioFalso(socketserver.ThreadingTCPServer):
    """Um servidor SMTP de mentira, local e de vida curta, que anota o que ouviu.

    Não é o `locmem` do Django de propósito: a verificação de conexão existe para falar com um
    servidor de verdade, e é a conversa que se confere aqui — inclusive que ela **não** traz
    `MAIL`, `RCPT` nem `DATA`.
    """

    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, *, aceita_a_conta=True, apresenta_se=True):
        self.ouvidos = []
        self.aceita_a_conta = aceita_a_conta
        self.apresenta_se = apresenta_se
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
        for linha in self.rfile:
            verbo = linha.decode(errors="replace").strip().split(" ")[0].upper()
            servidor.ouvidos.append(verbo)
            if verbo == "EHLO":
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


@pytest.fixture
def logs():
    """O que os registradores da aplicação escreveram no caso, já no formato que vai ao journal.

    O `caplog` não serve: o registrador `processo_seletivo` não propaga, de propósito. Aqui um
    manipulador próprio recebe o mesmo registro e o formata com o formatador de produção — que é o
    que decide o que sai, inclusive a pilha de uma exceção.
    """
    import logging

    from processo_seletivo.shared.observability import JsonFormatter

    linhas = []

    class _Coletor(logging.Handler):
        def emit(self, registro):
            linhas.append(self.format(registro))

    coletor = _Coletor()
    coletor.setFormatter(JsonFormatter())
    registrador = logging.getLogger("processo_seletivo")
    registrador.addHandler(coletor)
    yield linhas
    registrador.removeHandler(coletor)
