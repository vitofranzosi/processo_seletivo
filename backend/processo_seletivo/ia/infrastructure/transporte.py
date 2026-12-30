"""O pedido HTTP ao serviço de IA, comum a todos os adaptadores (252; 071, `R-008`).

**Redirecionamento é recusa** (FR-15603). O `urllib` segue o 301 e o 302 e leva o `Authorization`
junto, para qualquer servidor que a resposta indique — reproduzido em 30/12/2026 com dois servidores
locais. Um serviço de inferência não redireciona: se redirecionou, alguém mudou o endereço, e a
chave não vai atrás.

**Uma chamada por invocação, e nenhuma retentativa** (`FR-1505` da `071`). Cada tentativa disputa a
GPU; a falha volta como exceção com código, e quem chamou a traduz.

**Do corpo de um erro saem só dois nomes**: o tipo do erro, que separa o limite de gasto do limite
de uso — o LiteLLM responde 429 aos dois —, e o provedor que recusou, no OpenRouter.

**Pela biblioteca padrão**, como os outros clientes HTTP do projeto.
"""

from __future__ import annotations

import http.client
import json
from dataclasses import dataclass, field
from urllib import error, request

from processo_seletivo.ia.domain import falhas
from processo_seletivo.ia.domain.falhas import FalhaDoServico

ESGOTADO = "o serviço não respondeu no tempo-limite"
#: Uma resposta tem poucos KB; a lista de modelos, dezenas. Acima disto não é o que se pediu
#: (FR-15606).
LEITURA_MAXIMA = 4 * 1024 * 1024
LEITURA_DO_ERRO = 64 * 1024


class _SemRedirecionamento(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_ABRIDOR = request.build_opener(_SemRedirecionamento)


def abrir(pedido, *, timeout):
    """O único ponto que toca a rede. Os testes que não querem rede substituem esta função."""
    return _ABRIDOR.open(pedido, timeout=timeout)


@dataclass(frozen=True)
class Resposta:
    dados: dict
    cabecalhos: dict = field(default_factory=dict, repr=False)


def postar(url, corpo, *, tempo_limite, cabecalhos=None) -> Resposta:
    """Um `POST` JSON. Os cabeçalhos — inclusive a credencial — só existem dentro do `Request`."""
    return _pedir(
        request.Request(
            url,
            data=json.dumps(corpo).encode("utf-8"),
            headers={"Content-Type": "application/json", **(cabecalhos or {})},
            method="POST",
        ),
        tempo_limite,
    )


def obter(url, *, tempo_limite, cabecalhos=None) -> Resposta:
    return _pedir(request.Request(url, headers=dict(cabecalhos or {}), method="GET"), tempo_limite)


def _pedir(pedido, tempo_limite) -> Resposta:
    try:
        with abrir(pedido, timeout=tempo_limite) as resposta:
            bruto = resposta.read(LEITURA_MAXIMA + 1)
            recebidos = {
                nome.lower(): valor
                for nome, valor in (getattr(resposta, "headers", None) or {}).items()
            }
    except error.HTTPError as falha:
        raise _do_http(falha) from None
    except TimeoutError:
        raise FalhaDoServico(falhas.TEMPO_ESGOTADO, ESGOTADO) from None
    except error.URLError as falha:
        if isinstance(falha.reason, TimeoutError):
            raise FalhaDoServico(falhas.TEMPO_ESGOTADO, ESGOTADO) from None
        raise FalhaDoServico(falhas.INDISPONIVEL, "não foi possível falar com o serviço") from None
    except UnicodeError:
        # O endereço não se escreve num pedido HTTP. A página o recusa antes; aqui chega o que
        # vier de configuração.
        raise FalhaDoServico(falhas.INDISPONIVEL, "o endereço do serviço não é válido") from None
    except (OSError, http.client.HTTPException):
        raise FalhaDoServico(
            falhas.INDISPONIVEL, "a conexão com o serviço caiu no meio da resposta"
        ) from None
    if len(bruto) > LEITURA_MAXIMA:
        raise FalhaDoServico(falhas.RESPOSTA_MALFORMADA, "a resposta passou do tamanho máximo")
    try:
        dados = json.loads(bruto.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise FalhaDoServico(falhas.RESPOSTA_MALFORMADA, "o serviço não devolveu JSON") from None
    if not isinstance(dados, dict):
        raise FalhaDoServico(falhas.RESPOSTA_MALFORMADA, "a resposta não tem a forma esperada")
    return Resposta(dados, recebidos)


def _do_erro(falha) -> tuple[str, str]:
    """`(tipo do erro, provedor que recusou)`, do corpo do erro; vazios quando não há."""
    try:
        corpo = json.loads(falha.read(LEITURA_DO_ERRO).decode("utf-8"))["error"]
    except Exception:  # noqa: BLE001 — sem corpo legível, a recusa continua sendo a mesma
        return "", ""
    finally:
        falha.close()
    if not isinstance(corpo, dict):
        return "", ""
    metadados = corpo.get("metadata")
    provedor = metadados.get("provider_name") if isinstance(metadados, dict) else ""
    return str(corpo.get("type") or "")[:64], str(provedor or "")[:64]


def _do_http(falha) -> FalhaDoServico:
    codigo = falha.code
    tipo, provedor = _do_erro(falha)
    if 300 <= codigo < 400:
        return FalhaDoServico(
            falhas.REDIRECIONAMENTO, f"o serviço mandou o pedido para outro endereço ({codigo})"
        )
    if codigo == 402 or "budget" in tipo:
        return FalhaDoServico(
            falhas.ORCAMENTO_ESGOTADO, f"o serviço recusou por limite de gasto ({codigo})", provedor
        )
    if codigo == 429:
        return FalhaDoServico(
            falhas.LIMITE_DO_SERVICO, "o serviço recusou por limite de uso (429)", provedor
        )
    if codigo == 401:
        return FalhaDoServico(falhas.CHAVE_RECUSADA, "o serviço recusou a chave (401)", provedor)
    if codigo == 403:
        return FalhaDoServico(
            falhas.MODELO_NAO_LIBERADO, "a chave não dá acesso ao que foi pedido (403)", provedor
        )
    if codigo in (408, 504):
        # Um proxy no caminho desistiu antes do modelo: para quem espera, é tempo esgotado.
        return FalhaDoServico(falhas.TEMPO_ESGOTADO, ESGOTADO, provedor)
    if codigo in (400, 413, 422):
        return FalhaDoServico(
            falhas.PEDIDO_NAO_ACEITO, f"o serviço não aceitou o pedido ({codigo})", provedor
        )
    return FalhaDoServico(
        falhas.INDISPONIVEL, f"o serviço respondeu com erro HTTP {codigo}", provedor
    )
