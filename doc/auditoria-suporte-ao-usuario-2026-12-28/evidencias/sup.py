"""Apoio dos roteiros da auditoria de suporte: um cliente HTTP em processo, sobre o banco isolado.

As mesmas views, middlewares e o mesmo correio de mentira do servidor em execução; a diferença é
que o log da aplicação sai no terminal do roteiro, e dá para anotá-lo por cenário.
"""

import html
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
import django  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402

PASTA = Path(__file__).parent
CAIXA = PASTA / "caixa.jsonl"
MODO = PASTA / "modo"


def correio(modo):
    MODO.write_text(modo)


def caixa(para=None):
    if not CAIXA.exists():
        return []
    linhas = [json.loads(linha) for linha in CAIXA.read_text().splitlines() if linha.strip()]
    if para:
        linhas = [m for m in linhas if para in (m.get("para") or []) or m.get("recusado") == para]
    return linhas


def ultimo_codigo(para):
    for mensagem in reversed(caixa(para)):
        achado = re.search(r"\b(\d{6})\b", mensagem.get("texto", ""))
        if achado:
            return achado.group(1)
    return None


def texto(resposta, limite=1200):
    """O texto visível do <main>, sem marcação."""
    corpo = resposta.content.decode(errors="replace")
    principal = re.search(r"<main.*?</main>", corpo, re.S)
    corpo = principal.group(0) if principal else corpo
    corpo = re.sub(r"<(script|style|svg).*?</\1>", " ", corpo, flags=re.S)
    corpo = re.sub(r"<[^>]+>", " ", corpo)
    corpo = html.unescape(re.sub(r"\s+", " ", corpo)).strip()
    return corpo[:limite]


def recados(resposta):
    """Só as mensagens de aviso, erro e recusa da página."""
    corpo = resposta.content.decode(errors="replace")
    achados = re.findall(
        r'<(?:p|div|li|span|strong)[^>]*class="[^"]*(?:erro|aviso|recusa|mensagem|alerta|sucesso)[^"]*"[^>]*>(.*?)</(?:p|div|li|span|strong)>',
        corpo,
        re.S,
    )
    limpos = []
    for achado in achados:
        t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", achado))).strip()
        if t and t not in limpos:
            limpos.append(t)
    return limpos


class Pessoa:
    def __init__(self, email):
        self.email = email
        self.c = Client(HTTP_HOST="localhost")

    def get(self, caminho, **kw):
        return self.c.get(caminho, follow=True, **kw)

    def post(self, caminho, dados=None, **kw):
        return self.c.post(caminho, dados or {}, follow=True, **kw)

    def pedir_codigo(self):
        return self.post("/selecoes/acesso", {"email": self.email})

    def informar(self, codigo):
        return self.post("/selecoes/acesso/codigo", {"codigo": codigo, "email": self.email})

    def entrar(self):
        r = self.pedir_codigo()
        codigo = ultimo_codigo(self.email)
        assert codigo, f"sem código na caixa para {self.email}: {texto(r, 300)}"
        return self.informar(codigo)


def mostra(rotulo, resposta, limite=500):
    caminho = resposta.redirect_chain[-1][0] if getattr(resposta, "redirect_chain", None) else ""
    print(f"\n### {rotulo}\n    HTTP {resposta.status_code} {caminho}")
    for r in recados(resposta):
        print(f"    recado: {r}")
    if limite:
        print(f"    tela: {texto(resposta, limite)}")


def sql(consulta, parametros=None):
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute(consulta, parametros or [])
        colunas = [c[0] for c in cursor.description]
        return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]


def tabela(rotulo, linhas):
    print(f"\n--- banco: {rotulo} ({len(linhas)})")
    for linha in linhas:
        print("    " + " | ".join(f"{k}={v}" for k, v in linha.items()))
