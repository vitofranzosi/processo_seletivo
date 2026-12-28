"""As duas rotas da central: a página e os dados dela (232).

**Moram dentro da gestão, e não têm a moldura dela.** O login, os prazos e as recusas são os de lá;
o desenho é de televisão. Quem entra é decidido em `acesso.py`.

**Desligada, a central não existe** (FR-13413): 404, e não uma recusa que diga que ela está ali.
"""

from django.conf import settings
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_safe

from processo_seletivo.captacao import acesso, leitura
from processo_seletivo.interface import identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.estaticos import estatico

SCRIPT = "captacao/central.js"
FOLHA = "captacao/central.css"


def _exigir_ligada():
    if not settings.CENTRAL_DE_CAPTACAO:
        raise Http404


def _versao():
    """Muda quando a folha ou o script mudam: é o que faz a televisão se recarregar (EC-9)."""
    return "-".join(estatico(caminho).rpartition("?v=")[2] for caminho in (SCRIPT, FOLHA))


def _sem_guardar(resposta):
    resposta["Cache-Control"] = "no-store"
    return resposta


@require_safe
def central(request):
    _exigir_ligada()
    if acesso.PARAMETRO in request.GET:
        # A chave sai do endereço antes de a página existir: numa televisão, ele fica à vista.
        resumo = acesso.conferir_a_chave(request.GET[acesso.PARAMETRO])
        resto = request.GET.copy()
        del resto[acesso.PARAMETRO]
        destino = request.path + (f"?{resto.urlencode()}" if resto else "")
        return acesso.guardar(_sem_guardar(redirect(destino)), resumo)
    visitante = acesso.da_requisicao(request)
    if visitante is None:
        return identidade.pedir_identificacao(request)
    contexto = {"versao": _versao(), "da_gestao": visitante.da_gestao}
    return _sem_guardar(render(request, "captacao/central.html", contexto))


@require_safe
def dados(request):
    _exigir_ligada()
    try:
        visitante = acesso.da_requisicao(request)
    except DomainError:
        visitante = None
    if visitante is None:
        # JSON, e não a página de login: a tela se recarrega, e a página diz o que falta.
        return _sem_guardar(JsonResponse({"erro": "sem_acesso"}, status=403))
    pedidos, ilegiveis = leitura.editais_pedidos(request.GET.get("editais", ""))
    retrato = leitura.ler(
        agora=timezone.now(),
        pedidos=pedidos,
        unidade=visitante.unidade or request.GET.get("unidade", "").strip()[:100],
    )
    retrato["nao_encontrados"] = [*ilegiveis, *retrato["nao_encontrados"]]
    return _sem_guardar(JsonResponse({"versao": _versao(), **retrato}))
