"""As telas dos comunicados do Edital na gestão (192, contracts/telas.md).

**Módulo próprio, e não `views.py`**, como os avisos. Nenhuma view daqui levanta `Http404`: as
recusas são `DomainError`, que o middleware de recusas traduz em página com o mesmo status — o 404
do escopo alheio e da chave desligada é o `not_found` de sempre, e a falta de permissão no escopo é
a recusa explicada (403), que nomeia as bases. O módulo está na varredura do inventário de
negativas (`tests/test_gramatica_das_portas.py`).

**Escrever, conferir e publicar numa página só** (R1, UX-1206), no padrão do aviso: o texto; a
prévia abaixo, depois de "Guardar e ver a prévia"; e, para quem publica, o quadro das consequências,
a declaração e "Publicar o comunicado". POST-redirect-GET, sem htmx: o htmx não troca resposta 4xx.
"""

from uuid import uuid4

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from processo_seletivo.comunicados.application import comando, leitura, rascunhos
from processo_seletivo.comunicados.application import publicar as publicacao
from processo_seletivo.comunicados.domain import estado, nomes
from processo_seletivo.comunicados.domain import texto as dominio_do_texto
from processo_seletivo.comunicados.models import LIMITE_DO_TEXTO, LIMITE_DO_TITULO
from processo_seletivo.interface import identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

CHAVE_DO_SUCESSO = "comunicado_publicado"


def _ator_e_edital(request, edital_id, capacidade=comando.LER):
    """O ator, o Edital do escopo e as permissões — ou a recusa: 404 fora, 403 dentro sem base."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None, None
    comando.recusar_se_desligado()
    edital = comando.edital_do_ator(ator, edital_id)
    comando.exigir_base(ator, edital.processo, capacidade)
    return ator, edital, comando.permissoes(ator, edital.processo)


def _escolha_da_autoridade(edital):
    from processo_seletivo.interface.views import _escolha_da_autoridade as escolha

    return escolha(edital)


def _contexto_comum(edital, permissoes):
    recusa = estado.recusa(edital.processo, edital)
    return {
        "processo": edital.processo,
        "edital": edital,
        "permissoes": permissoes,
        "so_descarte": recusa == nomes.EM_EDITAL_CANCELADO,
        "indisponivel": recusa is not None,
        "limite_do_titulo": LIMITE_DO_TITULO,
        "limite_do_texto": LIMITE_DO_TEXTO,
        "declaracao": nomes.DECLARACAO,
        "carater_informativo": nomes.CARATER_INFORMATIVO,
    }


def _suspensao_na_orientacao(ator, edital):
    """O que a orientação diz da suspensão das inscrições (194, FR-9690, `contracts/telas.md` §6).

    Desde a `194` o GPS tem o ato: a orientação aponta para ele, com link para quem o pratica, e
    diz quem o pratica a quem não o alcança. Com a chave da suspensão desligada no ambiente, o ato
    não existe aqui, e a orientação diz só que um comunicado não interrompe as inscrições.
    """
    from processo_seletivo.inscricoes.application import suspensao_atos

    if not suspensao_atos.habilitado():
        return {"existe": False, "pode": False}
    return {"existe": True, "pode": suspensao_atos.pode_suspender(ator, edital)}


def _pode_retificar(ator):
    return ator.can("retificacao:elaborar")


# --- A listagem ---------------------------------------------------------------------------------


@require_http_methods(["GET"])
def comunicados(request, edital_id):
    """Os rascunhos e os publicados do Edital (FR-9467, `contracts/telas.md` §2)."""
    ator, edital, permissoes = _ator_e_edital(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    return marcar_como_privada(
        render(
            request,
            "interface/comunicados.html",
            {
                **_contexto_comum(edital, permissoes),
                "rascunhos": leitura.rascunhos_abertos(edital.id),
                "publicados": leitura.publicos_do_edital(edital.id),
                "descartado": request.session.pop("comunicado_descartado", False),
                "chave": f"ui-{uuid4().hex}",
            },
        )
    )


@require_http_methods(["POST"])
def comunicado_novo(request, edital_id):
    """Cria o rascunho e abre a página dele (`criar_rascunho`)."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    criado = rascunhos.criar_rascunho(
        actor=ator,
        edital_id=edital_id,
        idempotency_key=request.POST.get("chave") or "",
        correlation_id=getattr(request, "correlation_id", ""),
    )
    return redirect("interface:comunicado-rascunho", edital_id, criado["id"])


# --- A página do rascunho: escrever, conferir e publicar ---------------------------------------


def _avisos(problemas):
    """Os avisos de `problemas()`, com o campo para o `aria-describedby` (UX-1210)."""
    return [
        {"campo": problema.campo, "mensagem": problema.mensagem, "codigo": problema.codigo}
        for problema in problemas
    ]


def _item_da_lista(previa_montada):
    return {
        "numero": previa_montada.numero,
        "titulo": previa_montada.titulo,
        "data": previa_montada.data,
    }


def _desenhar_rascunho(
    request,
    ator,
    edital,
    permissoes,
    rascunho,
    *,
    previa_montada=None,
    erro=None,
    digitado=None,
    avisos=None,
    status=200,
):
    alvo_sem_efeito_por = None
    if rascunho.alvo_id:
        alvo_sem_efeito_por = rascunho.alvo.atos_que_o_tornam_sem_efeito.values_list(
            "numero", flat=True
        ).first()
    escolha = _escolha_da_autoridade(edital)
    autoridade_escolhida = (
        previa_montada.autoridade_id
        if previa_montada is not None and previa_montada.autoridade_id
        else str(rascunho.autoridade_id or "")
    )
    contexto = {
        **_contexto_comum(edital, permissoes),
        "rascunho": rascunho,
        "titulo": (digitado or {}).get("titulo", rascunho.titulo),
        "texto": (digitado or {}).get("texto", rascunho.texto),
        "motivo": (digitado or {}).get("motivo", rascunho.motivo_do_sem_efeito),
        "previa": previa_montada,
        "item_da_lista": _item_da_lista(previa_montada) if previa_montada else None,
        "avisos": avisos
        if avisos is not None
        else _avisos(previa_montada.problemas)
        if previa_montada
        else [],
        "erro": erro,
        "escolha_da_autoridade": escolha,
        "autoridade_escolhida": autoridade_escolhida,
        "alvo_sem_efeito_por": alvo_sem_efeito_por,
        "pode_retificar": _pode_retificar(ator),
        "suspensao": _suspensao_na_orientacao(ator, edital),
        "chave": f"ui-{uuid4().hex}",
    }
    return marcar_como_privada(
        render(request, "interface/comunicado_rascunho.html", contexto, status=status)
    )


def _texto_mudou(rascunho, request):
    """Se o formulário de quem elabora traz texto diferente do gravado (a prévia não o cobre)."""
    campos = (
        ("titulo", rascunho.titulo),
        ("texto", rascunho.texto),
        ("autoridade", str(rascunho.autoridade_id or "")),
    )
    for nome, gravado in campos:
        if nome in request.POST and dominio_do_texto.normalizar(
            request.POST.get(nome)
        ) != dominio_do_texto.normalizar(gravado):
            return True
    return False


def _gravar(request, ator, edital, rascunho):
    return rascunhos.gravar_rascunho(
        actor=ator,
        edital_id=edital.id,
        rascunho_id=rascunho.pk,
        revisao_lida=request.POST.get("revisao"),
        titulo=request.POST.get("titulo", ""),
        texto=request.POST.get("texto", ""),
        autoridade_id=request.POST.get("autoridade") or None,
        motivo_do_sem_efeito=request.POST.get("motivo"),
    )


@require_http_methods(["GET", "POST"])
def comunicado_rascunho(request, edital_id, rascunho_id):
    """A página do rascunho (`contracts/telas.md` §3): escrever, conferir e publicar."""
    ator, edital, permissoes = _ator_e_edital(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    rascunho = rascunhos._rascunho(edital, rascunho_id)
    destino = reverse("interface:comunicado-rascunho", args=[edital.id, rascunho.pk])
    if not rascunho.aberto:
        return redirect("interface:comunicados", edital.id)
    so_descarte = estado.so_descarte(edital.processo, edital)
    if request.method == "POST":
        acao = request.POST.get("acao") or ""
        try:
            if acao == "previa" and permissoes.elabora and not so_descarte:
                _gravar(request, ator, edital, rascunho)
                return redirect(f"{destino}?previa=1#previa")
            if acao == "previa" and permissoes.publica:
                autoridade = request.POST.get("autoridade") or ""
                return redirect(f"{destino}?previa=1&autoridade={autoridade}#previa")
            if acao == "desligar" and permissoes.elabora:
                rascunhos.desligar_do_alvo(
                    actor=ator,
                    edital_id=edital.id,
                    rascunho_id=rascunho.pk,
                    revisao_lida=request.POST.get("revisao"),
                )
                return redirect(destino)
            if acao == "publicar":
                if permissoes.elabora and _texto_mudou(rascunho, request):
                    # Sem script, o botão não desabilitou: grava o que foi escrito e mostra a
                    # prévia nova, em vez de publicar o texto antigo (FR-9452).
                    _gravar(request, ator, edital, rascunho)
                    raise DomainError(
                        nomes.PREVIA_DESATUALIZADA,
                        "O texto mudou depois da prévia. Confira a prévia nova abaixo antes de "
                        "publicar.",
                        409,
                    )
                publicado = publicacao.publicar(
                    actor=ator,
                    edital_id=edital.id,
                    rascunho_id=rascunho.pk,
                    assinatura_da_previa=request.POST.get("assinatura") or "",
                    declaracao_marcada=request.POST.get("declaracao") == "1",
                    autoridade_id=request.POST.get("autoridade") or None,
                    idempotency_key=request.POST.get("chave") or "",
                    correlation_id=getattr(request, "correlation_id", ""),
                )
                request.session[CHAVE_DO_SUCESSO] = {"numero": publicado["numero"]}
                return redirect("interface:detalhe", edital.id)
            raise DomainError("acao_desconhecida", "Escolha o que fazer.", 422)
        except DomainError as recusa:
            if recusa.status == 404 or recusa.status == 403:
                raise
            rascunho.refresh_from_db()
            if not rascunho.aberto:
                return redirect("interface:comunicados", edital.id)
            digitado = None
            if recusa.code == nomes.RASCUNHO_ALTERADO:
                digitado = {
                    "titulo": request.POST.get("titulo", ""),
                    "texto": request.POST.get("texto", ""),
                    "motivo": request.POST.get("motivo", ""),
                }
            previa_montada = None
            # O estado pode ter mudado no meio — o Edital cancelado entre a prévia e a publicação: o
            # Edital é relido, e a prévia de agora, se o estado ainda a admite. A recusa dela não
            # pode tomar o lugar da página, que é onde a pessoa lê o motivo e descarta.
            edital.refresh_from_db()
            edital.processo.refresh_from_db()
            if (
                not estado.so_descarte(edital.processo, edital)
                and recusa.code != nomes.RASCUNHO_ALTERADO
            ):
                try:
                    previa_montada = publicacao.previa(
                        actor=ator,
                        edital_id=edital.id,
                        rascunho_id=rascunho.pk,
                        autoridade_id=request.POST.get("autoridade") or None,
                    )
                except DomainError:
                    previa_montada = None
            return _desenhar_rascunho(
                request,
                ator,
                edital,
                permissoes,
                rascunho,
                previa_montada=previa_montada,
                erro=recusa,
                digitado=digitado,
                status=409 if recusa.status == 409 else 422,
            )
    previa_montada = None
    # Quem só publica vê a prévia já montada ao abrir (UX-1203); quem elabora, depois de guardar.
    if not so_descarte and (request.GET.get("previa") or not permissoes.elabora):
        previa_montada = publicacao.previa(
            actor=ator,
            edital_id=edital.id,
            rascunho_id=rascunho.pk,
            autoridade_id=request.GET.get("autoridade") or None,
        )
    avisos = None
    if previa_montada is None and permissoes.elabora and (rascunho.titulo or rascunho.texto):
        avisos = _avisos(
            dominio_do_texto.problemas(
                rascunho.titulo,
                rascunho.texto,
                rascunho.motivo_do_sem_efeito if rascunho.alvo_id else None,
            )
        )
    return _desenhar_rascunho(
        request, ator, edital, permissoes, rascunho, previa_montada=previa_montada, avisos=avisos
    )


def _resposta_do_pdf(documento, nome):
    resposta = HttpResponse(documento, content_type="application/pdf")
    resposta["Content-Disposition"] = f'inline; filename="{nome}"'
    resposta["Cache-Control"] = "no-store"
    return resposta


@require_http_methods(["GET"])
def comunicado_previa_pdf(request, edital_id, rascunho_id):
    """O PDF da prévia, com a marca PRÉVIA: composto na hora, nunca guardado (T-006)."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    previa_montada = publicacao.previa(
        actor=ator,
        edital_id=edital_id,
        rascunho_id=rascunho_id,
        autoridade_id=request.GET.get("autoridade") or None,
    )
    return _resposta_do_pdf(
        publicacao.documento_da_previa(previa_montada),
        f"previa-comunicado-{previa_montada.numero}.pdf",
    )


@require_http_methods(["POST"])
def comunicado_descartar(request, edital_id, rascunho_id):
    """Descarta o rascunho, com a trilha; disponível também no Edital cancelado (FR-9457)."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    rascunhos.descartar_rascunho(
        actor=ator,
        edital_id=edital_id,
        rascunho_id=rascunho_id,
        idempotency_key=request.POST.get("chave") or "",
        correlation_id=getattr(request, "correlation_id", ""),
    )
    request.session["comunicado_descartado"] = True
    return redirect("interface:comunicados", edital_id)


# --- O detalhe e o sem efeito -------------------------------------------------------------------


def _publicado_ou_404(edital, numero):
    achado = leitura.detalhe(edital.id, numero)
    if achado is None:
        raise comando.nao_encontrado()
    return achado


@require_http_methods(["GET"])
def comunicado(request, edital_id, numero):
    """O detalhe de um comunicado publicado (FR-9468, `contracts/telas.md` §6)."""
    ator, edital, permissoes = _ator_e_edital(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    linha, conteudo, ato = _publicado_ou_404(edital, numero)
    return marcar_como_privada(
        render(
            request,
            "interface/comunicado_detalhe.html",
            {
                **_contexto_comum(edital, permissoes),
                "comunicado": linha,
                "conteudo": conteudo,
                "ato": ato,
                "pode_ver_historico": ator.can("auditoria:consultar"),
                "pode_tornar_sem_efeito": linha.pode_ser_alvo
                and permissoes.alguma
                and not estado.recusa(edital.processo, edital),
            },
        )
    )


@require_http_methods(["GET", "POST"])
def comunicado_sem_efeito(request, edital_id, numero):
    """Tornar sem efeito: o motivo primeiro, e cada caminho diz o que publica (UX-1207, §7).

    "Publicar um comunicado novo no lugar" cria o rascunho do substituto (quem elabora); "Só tornar
    sem efeito" mostra, nesta mesma página, a prévia do texto gerado e o bloco de publicar (quem
    publica), **sem rascunho gravado**: desistir aqui não deixa nada para trás.
    """
    ator, edital, permissoes = _ator_e_edital(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    linha, _, _ = _publicado_ou_404(edital, numero)
    if not linha.pode_ser_alvo or estado.recusa(edital.processo, edital):
        return redirect("interface:comunicado", edital.id, linha.numero)
    erro, previa_montada = None, None
    motivo = (request.POST.get("motivo") or "").strip()
    # O padrão é o do wireframe (§7): "Publicar um comunicado novo no lugar", para quem elabora.
    caminho = request.POST.get("caminho") or ("substituto" if permissoes.elabora else "so")
    if not permissoes.elabora:
        caminho = "so"
    elif not permissoes.publica:
        caminho = "substituto"
    if request.method == "POST":
        acao = request.POST.get("acao") or ""
        try:
            if acao == "continuar" and caminho == "substituto":
                criado = rascunhos.preparar_substituto(
                    actor=ator,
                    edital_id=edital.id,
                    numero=linha.numero,
                    motivo=motivo,
                    idempotency_key=request.POST.get("chave") or "",
                    correlation_id=getattr(request, "correlation_id", ""),
                )
                return redirect("interface:comunicado-rascunho", edital.id, criado["id"])
            if acao == "publicar":
                publicado = publicacao.publicar_sem_efeito(
                    actor=ator,
                    edital_id=edital.id,
                    numero=linha.numero,
                    motivo=motivo,
                    assinatura_da_previa=request.POST.get("assinatura") or "",
                    declaracao_marcada=request.POST.get("declaracao") == "1",
                    autoridade_id=request.POST.get("autoridade") or None,
                    idempotency_key=request.POST.get("chave") or "",
                    correlation_id=getattr(request, "correlation_id", ""),
                )
                request.session[CHAVE_DO_SUCESSO] = {"numero": publicado["numero"]}
                return redirect("interface:detalhe", edital.id)
            if acao in ("continuar", "previa") and caminho == "so":
                previa_montada = publicacao.previa_do_sem_efeito(
                    actor=ator,
                    edital_id=edital.id,
                    numero=linha.numero,
                    motivo=motivo,
                    autoridade_id=request.POST.get("autoridade") or None,
                )
            else:
                raise DomainError("acao_desconhecida", "Escolha como corrigir.", 422)
        except DomainError as recusa:
            if recusa.status in (403, 404):
                raise
            erro = recusa
            if acao == "publicar" and recusa.code != nomes.MOTIVO_INVALIDO:
                try:
                    previa_montada = publicacao.previa_do_sem_efeito(
                        actor=ator,
                        edital_id=edital.id,
                        numero=linha.numero,
                        motivo=motivo,
                        autoridade_id=request.POST.get("autoridade") or None,
                    )
                except DomainError:
                    previa_montada = None
    return marcar_como_privada(
        render(
            request,
            "interface/comunicado_sem_efeito.html",
            {
                **_contexto_comum(edital, permissoes),
                "comunicado": linha,
                "motivo": motivo,
                "caminho": caminho,
                "previa": previa_montada,
                "item_da_lista": _item_da_lista(previa_montada) if previa_montada else None,
                "avisos": _avisos(previa_montada.problemas) if previa_montada else [],
                "erro": erro,
                "escolha_da_autoridade": _escolha_da_autoridade(edital),
                "autoridade_escolhida": (
                    previa_montada.autoridade_id
                    if previa_montada
                    else request.POST.get("autoridade", "")
                ),
                "chave": request.POST.get("chave") or f"ui-{uuid4().hex}",
            },
            status=409 if erro is not None and erro.status == 409 else 200,
        )
    )


@require_http_methods(["GET"])
def comunicado_sem_efeito_previa_pdf(request, edital_id, numero):
    """O PDF da prévia do "Só tornar sem efeito", com a marca PRÉVIA, nunca guardado."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    previa_montada = publicacao.previa_do_sem_efeito(
        actor=ator,
        edital_id=edital_id,
        numero=numero,
        motivo=request.GET.get("motivo") or "",
        autoridade_id=request.GET.get("autoridade") or None,
    )
    return _resposta_do_pdf(
        publicacao.documento_da_previa(previa_montada),
        f"previa-comunicado-{previa_montada.numero}.pdf",
    )


# --- O bloco do Centro do Edital ---------------------------------------------------------------


def no_cartao_por_intencao(edital, bloco):
    """O comunicado em "Precisa fazer outra coisa?" (198, FR-10017, FR-10018), ou `None`.

    `None` quando ele não existe para este Edital agora — a chave desligada, ou o estado que o
    recusa —, e então nem a quem conduz a linha aparece. Senão, se a pessoa o pratica: a mesma
    condição do link que "Ações e consultas" oferecia, lida do bloco que o Centro já montou.
    """
    if not comando.habilitado() or estado.recusa(edital.processo, edital) is not None:
        return None
    return bool(bloco and bloco["permissoes"].alguma)


def bloco_do_centro(request, ator, edital):
    """O que o cartão "Documentos publicados" mostra dos comunicados (FR-9466, §1), ou `None`.

    Desligada a chave, o cartão é o de hoje (FR-9481). Duas consultas, constantes: os três mais
    recentes com o total, e a contagem dos rascunhos para quem pode vê-los (T-023).
    """
    if not comando.habilitado():
        return None
    if estado.recusa(edital.processo, edital) == nomes.INDISPONIVEL:
        return None
    permissoes = comando.permissoes(ator, edital.processo)
    no_centro = leitura.do_centro(edital.id, ve_rascunhos=permissoes.alguma)
    so_descarte = estado.so_descarte(edital.processo, edital)
    if not no_centro.total and not (permissoes.elabora and not so_descarte):
        if not no_centro.rascunhos:
            return None
    return {
        "recentes": no_centro.recentes,
        "total": no_centro.total,
        "rascunhos": no_centro.rascunhos,
        "permissoes": permissoes,
        "pode_criar": permissoes.elabora and not so_descarte,
        "so_descarte": so_descarte,
        "publicado_agora": request.session.pop(CHAVE_DO_SUCESSO, None),
        "chave": f"ui-{uuid4().hex}",
    }
