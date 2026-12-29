"""A página do erro interno, com código e horário (235, FR-13720 a FR-13725).

**Não depende do banco nem da sessão** (`FR-12701` da `225`), que podem ser o que falhou. O código
sai da correlação da requisição, e a linha do erro no log leva os dois.

**O registro é o que sobra depois da página** (decisão 005): usa a conexão que a requisição já
tinha, se ela responde, e nunca abre outra — banco fora do ar não pode atrasar a página de erro.
"""

import uuid

from django.db import connection
from django.http import HttpResponseServerError
from django.template import loader
from django.utils import timezone

from processo_seletivo.apoio.application import tentativas
from processo_seletivo.apoio.domain import nomes
from processo_seletivo.shared import requisicao


def pagina(request, *_args, **_kwargs):
    correlacao = getattr(request, "correlation_id", "") or requisicao.correlacao()
    if not correlacao:
        # Falhou antes de a correlação nascer: ganha uma agora, para a linha do log levar a mesma.
        correlacao = request.correlation_id = str(uuid.uuid4())
    corpo = loader.get_template("500.html").render(
        {"referencia": requisicao.referencia(correlacao), "quando": timezone.now()}
    )
    _registrar(request, correlacao)
    return HttpResponseServerError(corpo)


def _registrar(request, correlacao):
    try:
        if connection.connection is None or not connection.is_usable():
            return
        ato = requisicao.ato_em_curso() or {
            "ato": nomes.PAGINA,
            "pessoa": _pessoa(request),
            "detalhe": {"pagina": getattr(request.resolver_match, "view_name", "") or ""},
        }
        tentativas.registrar(
            natureza=nomes.FALHA, motivo=nomes.MOTIVO_DA_FALHA, correlacao=correlacao, **ato
        )
    except Exception:  # noqa: BLE001 — a página de erro não pode falhar por causa do registro
        return


def _pessoa(request):
    """A candidata da sessão, quando a falha foi no portal. Na gestão, ninguém: não é candidato."""
    if not request.path.startswith("/selecoes/"):
        return ""
    from processo_seletivo.portal.identidade import identidade_autenticada

    conta = identidade_autenticada(request)
    return conta.subject if conta else ""


__all__ = ["pagina"]
