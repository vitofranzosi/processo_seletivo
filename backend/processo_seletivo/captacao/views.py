"""As duas rotas da central: a página e os dados dela (232).

**Sem login, e de propósito** (D-004): quem restringe é o proxy, como em `/diagnostico`. Uma sessão
de gestor aberta num corredor daria a gestão inteira a quem passasse. O que sai daqui é agregado.

**Desligada, a central não existe** (FR-13413): 404, e não uma recusa que diga que ela está ali.
"""

from django.conf import settings
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_safe

from processo_seletivo.captacao import leitura
from processo_seletivo.shared.estaticos import estatico

SCRIPT = "captacao/central.js"
FOLHA = "captacao/central.css"


def _exigir_ligada():
    if not settings.CENTRAL_DE_CAPTACAO:
        raise Http404


def _versao():
    """Muda quando a folha ou o script mudam: é o que faz a televisão se recarregar (EC-9)."""
    return "-".join(estatico(caminho).rpartition("?v=")[2] for caminho in (SCRIPT, FOLHA))


@require_safe
def central(request):
    _exigir_ligada()
    return render(request, "captacao/central.html", {"versao": _versao()})


@require_safe
def dados(request):
    _exigir_ligada()
    pedidos, ilegiveis = leitura.editais_pedidos(request.GET.get("editais", ""))
    retrato = leitura.ler(
        agora=timezone.now(),
        pedidos=pedidos,
        unidade=request.GET.get("unidade", "").strip()[:100],
    )
    retrato["nao_encontrados"] = [*ilegiveis, *retrato["nao_encontrados"]]
    resposta = JsonResponse({"versao": _versao(), **retrato})
    resposta["Cache-Control"] = "no-store"
    return resposta
