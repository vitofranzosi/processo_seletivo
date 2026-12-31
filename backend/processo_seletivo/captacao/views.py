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

from processo_seletivo.captacao import acesso, leitura, televisoes
from processo_seletivo.shared.estaticos import estatico

SCRIPT = "captacao/central.js"
FOLHA = "captacao/central.css"


def exigir_ligada():
    if not settings.CENTRAL_DE_CAPTACAO:
        raise Http404


def _versao():
    """Muda quando a folha ou o script mudam: é o que faz a televisão se recarregar (EC-9)."""
    return "-".join(estatico(caminho).rpartition("?v=")[2] for caminho in (SCRIPT, FOLHA))


def sem_guardar(resposta):
    resposta["Cache-Control"] = "no-store"
    return resposta


@require_safe
def central(request):
    exigir_ligada()
    if acesso.PARAMETRO in request.GET:
        # A chave sai do endereço antes de a página existir: numa televisão, ele fica à vista.
        televisao = acesso.conferir_a_chave(request.GET[acesso.PARAMETRO])
        resto = request.GET.copy()
        del resto[acesso.PARAMETRO]
        destino = request.path + (f"?{resto.urlencode()}" if resto else "")
        resposta = sem_guardar(redirect(destino))
        if acesso.entra_pela_permissao(request):
            # Quem criou o link e o experimenta no próprio navegador (234, EC-4). Guardado, o cookie
            # deixaria a central aberta naquele computador depois que a sessão dele vencesse.
            return resposta
        return acesso.guardar(resposta, televisao)
    visitante = acesso.da_requisicao(request, timezone.now())
    if visitante is None:
        confirmacao = acesso.confirmacao_guardada(request)
        if confirmacao is not None:
            # Passaram os sete dias, ou o acesso terminou: a página do convite diz qual dos dois.
            return redirect("interface:central-de-captacao-convite", confirmacao.convite.pk)
        return acesso.recusar(request)
    resposta = sem_guardar(
        render(request, "captacao/central.html", {"versao": _versao(), "visitante": visitante})
    )
    if visitante.televisao:
        # O link vale até ser retirado, e o cookie, um ano: renovado, ele não vence na parede.
        acesso.guardar(resposta, visitante.televisao)
    return resposta


@require_safe
def dados(request):
    exigir_ligada()
    agora = timezone.now()
    visitante = acesso.da_requisicao(request, agora)
    if visitante is None:
        # JSON, e não a página de login: a tela se recarrega, e a página diz o que falta.
        return sem_guardar(JsonResponse({"erro": "sem_acesso"}, status=403))
    if visitante.televisao:
        televisoes.registrar_consulta(visitante.televisao, agora)
    pedidos, ilegiveis = leitura.editais_pedidos(request.GET.get("editais", ""))
    retrato = leitura.ler(
        agora=agora,
        pedidos=pedidos,
        unidade=visitante.unidade,
        editais=visitante.editais,
        encerradas=not visitante.televisao,
    )
    retrato["nao_encontrados"] = [*ilegiveis, *retrato["nao_encontrados"]]
    return sem_guardar(JsonResponse({"versao": _versao(), **retrato}))
