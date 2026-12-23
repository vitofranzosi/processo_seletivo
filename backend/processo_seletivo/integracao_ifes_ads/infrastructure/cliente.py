"""A chamada ao ifes-ads: corpo, assinatura e classificação da resposta (210, FR-11414, FR-11415,
D-008).

**`urllib`, como os outros dois clientes HTTP do projeto** (a loteria em `sorteios`, a inferência em
`duvidas`): nenhuma dependência nova para um POST.

**Sem redirecionamento.** O `urllib` segue o 301 e o 302 de um POST trocando-o por um GET sem corpo,
e o 200 de uma página qualquer no fim do caminho pareceria entrega. Aqui todo 3xx é resposta fora do
contrato, e falha definitiva com alerta: alguém mudou o endereço.

**A entrega exige a resposta do contrato, e não só o código.** Um 200 sem `{"situacao":
"ja_recebido"}` pode ser um portal de proxy, e marcar entregue o que o ifes-ads nunca viu perderia o
evento em silêncio.

**Do que volta, só o código e o campo `erro`.** O corpo da resposta não é gravado nem escrito em log
(D-007), e a exceção vira o nome da classe, nunca a mensagem, que pode trazer o endereço.
"""

import hashlib
import hmac
import http.client
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from processo_seletivo.integracao_ifes_ads.domain import nomes

CLIENTE = "processo-seletivo"
#: O quanto da resposta se lê: o contrato responde com uma ou duas chaves.
LEITURA_MAXIMA = 4096


@dataclass(frozen=True)
class Resposta:
    resultado: str
    codigo_http: int | None = None
    codigo_erro: str = ""


def corpo(dados):
    """Os bytes que vão no fio, e que a assinatura cobre byte a byte."""
    return json.dumps(dados, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def assinar(segredo, timestamp, corpo_bruto):
    mensagem = str(timestamp).encode("ascii") + b"." + corpo_bruto
    return "v1=" + hmac.new(segredo, mensagem, hashlib.sha256).hexdigest()


def _json(conteudo):
    try:
        dados = json.loads(conteudo.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def classificar(codigo_http, conteudo):
    """A tabela de respostas do contrato. O que ela não prevê é falha definitiva."""
    dados = _json(conteudo)
    erro = dados.get("erro") if isinstance(dados.get("erro"), str) else ""
    situacao = dados.get("situacao")
    if codigo_http == 202 and situacao == "aceito":
        return Resposta(nomes.ACEITO, codigo_http)
    if codigo_http == 200 and situacao == "ja_recebido":
        return Resposta(nomes.JA_RECEBIDO, codigo_http)
    if codigo_http == 401 and erro == nomes.ERRO_HORARIO_FORA_DA_JANELA:
        return Resposta(nomes.FORA_DA_JANELA, codigo_http, erro)
    if codigo_http >= 500:
        return Resposta(nomes.INDISPONIVEL, codigo_http, erro[:64])
    if codigo_http in (400, 401, 413) and erro:
        return Resposta(nomes.RECUSADO, codigo_http, erro[:64])
    return Resposta(nomes.RECUSADO, codigo_http, nomes.ERRO_RESPOSTA_FORA_DO_CONTRATO)


class _SemRedirecionamento(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_ABRIDOR = urllib.request.build_opener(_SemRedirecionamento)


def _nome_da_falha(erro):
    razao = getattr(erro, "reason", None)
    if isinstance(erro, urllib.error.URLError) and isinstance(razao, BaseException):
        return f"URLError:{type(razao).__name__}"[:64]
    return type(erro).__name__[:64]


def enviar(*, url, segredo, corpo_bruto, tempo_limite, relogio=time.time):
    """Uma tentativa. Nunca levanta: toda falha vira `Resposta` classificada."""
    timestamp = int(relogio())
    pedido = urllib.request.Request(
        url,
        data=corpo_bruto,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "X-IfesAds-Cliente": CLIENTE,
            "X-IfesAds-Timestamp": str(timestamp),
            "X-IfesAds-Assinatura": assinar(segredo, timestamp, corpo_bruto),
        },
    )
    try:
        with _ABRIDOR.open(pedido, timeout=tempo_limite) as resposta:
            return classificar(resposta.status, resposta.read(LEITURA_MAXIMA))
    except urllib.error.HTTPError as erro:
        try:
            conteudo = erro.read(LEITURA_MAXIMA)
        except (OSError, http.client.HTTPException):
            conteudo = b""
        finally:
            erro.close()
        return classificar(erro.code, conteudo)
    except (OSError, http.client.HTTPException) as erro:
        # `URLError`, `TimeoutError`, `ConnectionError` e o TLS são `OSError`: o ifes-ads está fora
        # do alcance, e a próxima tentativa vem pela escada.
        return Resposta(nomes.INDISPONIVEL, None, _nome_da_falha(erro))


__all__ = ["CLIENTE", "Resposta", "assinar", "classificar", "corpo", "enviar"]
