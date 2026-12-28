"""A tela em que o Gestor dá à TV da sala o link da central (234).

**O link aparece na resposta do próprio envio, e não depois de um redirecionamento** (D-005): para
atravessá-lo, a chave teria de ir à sessão, que mora no banco. Recarregar repete o envio, e as duas
repetições são recusadas em `televisoes.py`.
"""

from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_http_methods, require_POST

from processo_seletivo.captacao import acesso, televisoes
from processo_seletivo.captacao.models import Televisao
from processo_seletivo.captacao.views import exigir_ligada, sem_guardar
from processo_seletivo.interface import identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

CHAVE_DO_FEITO = "televisao_retirada"
ROTA = "interface:central-de-captacao-tvs"


def _tela(request, ator, agora, *, status=200, **contexto):
    da_unidade = Televisao.objects.filter(unidade=ator.institution_scope).prefetch_related(
        "editais"
    )
    resposta = render(
        request,
        "captacao/televisoes.html",
        {
            "em_vigor": da_unidade.filter(retirada_em__isnull=True).order_by("nome"),
            "retiradas": da_unidade.filter(retirada_em__isnull=False).order_by("-retirada_em"),
            "escolhas": televisoes.editais_a_escolher(ator.institution_scope, agora),
            "limite_do_nome": televisoes.LIMITE_DO_NOME,
            **contexto,
        },
        status=status,
    )
    return sem_guardar(marcar_como_privada(resposta))


def _com_o_link(request, ator, agora, televisao, chave):
    endereco = request.build_absolute_uri(reverse("interface:central-de-captacao"))
    return _tela(
        request, ator, agora, criada=televisao, link=f"{endereco}?{acesso.PARAMETRO}={chave}"
    )


@require_http_methods(["GET", "POST"])
def tvs(request):
    exigir_ligada()
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    televisoes.exigir_permissao(ator)
    agora = timezone.now()
    if request.method == "GET":
        return _tela(request, ator, agora, retirada=request.session.pop(CHAVE_DO_FEITO, None))
    digitado = {
        "nome": request.POST.get("nome", ""),
        "editais": request.POST.getlist("edital"),
        "rodizio": "rodizio" in request.POST,
    }
    try:
        televisao, chave = televisoes.criar(
            ator=ator,
            agora=agora,
            correlation_id=getattr(request, "correlation_id", ""),
            **digitado,
        )
    except DomainError as recusa:
        return _tela(request, ator, agora, status=recusa.status, erro=recusa, digitado=digitado)
    return _com_o_link(request, ator, agora, televisao, chave)


@require_http_methods(["GET", "POST"])
def gerar_outro(request, televisao_id):
    exigir_ligada()
    if request.method == "GET":
        # O endereço fica na barra depois do envio: aberto de novo, leva à lista.
        return redirect(ROTA)
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    agora = timezone.now()
    try:
        televisao, chave = televisoes.gerar_outro(
            ator=ator,
            televisao_id=televisao_id,
            link_de=_instante(request.POST.get("link_de", "")),
            agora=agora,
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as recusa:
        if recusa.code != "link_ja_trocado":
            raise
        return _tela(request, ator, agora, status=recusa.status, ja_trocado=recusa)
    return _com_o_link(request, ator, agora, televisao, chave)


def _instante(texto):
    try:
        return parse_datetime(texto)
    except ValueError:
        return None


@require_POST
def retirar(request, televisao_id):
    exigir_ligada()
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    televisao = televisoes.retirar(
        ator=ator,
        televisao_id=televisao_id,
        agora=timezone.now(),
        correlation_id=getattr(request, "correlation_id", ""),
    )
    request.session[CHAVE_DO_FEITO] = televisao.nome
    return redirect(ROTA)
