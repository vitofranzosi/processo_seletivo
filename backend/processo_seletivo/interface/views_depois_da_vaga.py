"""A tela em que a comissão escreve o que acontece depois da vaga confirmada (241, US3).

**Pende do marco, como a convocação**, porque é dela que se chega e a ela que se volta; o texto é do
Perfil. Módulo próprio, com as portas de `views.py`: nenhum `Http404` nasce aqui.
"""

from uuid import uuid4

from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from processo_seletivo.convocacao.models import TextoDepoisDaVaga
from processo_seletivo.interface import conducao_da_convocacao, identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada


@require_http_methods(["GET", "POST"])
def depois_da_vaga(request, edital_id, marco_id):
    """Mostra o que a pessoa já lê do Edital e o texto publicado; no POST, grava o seguinte."""
    from processo_seletivo.convocacao.application import depois_da_vaga as nucleo
    from processo_seletivo.interface import views
    from processo_seletivo.portal.atendimento import trechos_depois_da_vaga
    from processo_seletivo.publicacoes.application.selectors import effective_version

    ator, edital, _ = views._edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    dados = request.POST if request.method == "POST" else request.GET
    lista_id = views._recorte_pedido(edital, marco_id, dados.get("lista"))
    perfil_id = str(views._perfil_do_marco(edital, marco_id))
    destino = views._volta_para_convocacao(edital_id, marco_id, lista_id)
    erro = None
    if request.method == "POST":
        try:
            request.session["resultado_da_convocacao"] = nucleo.escrever(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                perfil_id=perfil_id,
                texto=request.POST.get("texto"),
                lido=request.POST.get("lido"),
                em_todos=request.POST.get("em_todos") == "1",
                lido_de_todos=request.POST.get("lido_de_todos", ""),
                idempotency_key=request.POST.get("chave") or uuid4().hex,
                correlation_id=f"interface-depois-da-vaga-{edital_id}",
            )
            request.session["acao_da_convocacao"] = "depois_da_vaga"
            return redirect(destino)
        except DomainError as recusa:
            erro = recusa
    conteudo = effective_version(edital_id=edital.id).content
    registros = nucleo.ultimos(edital.id)
    ultimo = registros.get(perfil_id)
    outros = [str(p["id"]) for p in conteudo.get("profiles") or [] if str(p["id"]) != perfil_id]
    publicado = ultimo if ultimo is not None and ultimo.texto else None
    return marcar_como_privada(
        render(
            request,
            "interface/depois_da_vaga.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "lista_id": lista_id,
                "contexto_do_recorte": conducao_da_convocacao.contexto_do_recorte(
                    edital, marco_id, lista_id
                ),
                "voltar": destino,
                "publicado": publicado,
                # **Na recusa, o texto de quem escreveu continua no campo**: perdê-lo por um limite
                # ou por outra pessoa ter salvado antes obrigaria a escrever de novo.
                "texto": (
                    request.POST.get("texto", "")
                    if erro is not None
                    else (publicado.texto if publicado else "")
                ),
                "lido": ultimo.id if ultimo is not None else "",
                "lido_de_todos": nucleo.assinatura(registros),
                # O conflito mostra o que a outra pessoa publicou: o campo só traz o recusado.
                "mudou": erro is not None and erro.code == nucleo.TEXTO_MUDOU,
                "admite_escrita": nucleo.admite_escrita(edital),
                "limite": TextoDepoisDaVaga.LIMITE,
                "trechos": trechos_depois_da_vaga(conteudo),
                "outros_perfis": len(outros),
                "outros_com_texto": sum(1 for p in outros if p in registros and registros[p].texto),
                "em_todos": erro is not None and request.POST.get("em_todos") == "1",
                "erro": erro,
                "chave_idempotencia": uuid4().hex,
            },
            status=erro.status if erro is not None else 200,
        )
    )
