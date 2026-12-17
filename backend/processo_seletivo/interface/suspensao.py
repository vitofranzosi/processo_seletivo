"""As telas da suspensão e da retomada das inscrições na gestão (194, `contracts/telas.md` §2 e §3).

**Módulo próprio, e não `views.py`**, como os comunicados e os avisos. Nenhuma view daqui levanta
`Http404`: as recusas são `DomainError`, que o middleware de recusas traduz em página com o mesmo
status — o 404 do escopo alheio e da chave desligada é o `not_found` de sempre, e a falta da
capacidade no escopo é a recusa explicada (403). O módulo está na varredura do inventário de
negativas (`tests/test_gramatica_das_portas.py`).

**Escrever, conferir e publicar numa página só** (UX-1402), no padrão do comunicado: o que o ato faz
e o alcance, antes do primeiro campo (UX-1401); o motivo e a autoridade; a prévia abaixo, depois de
"Ver a prévia"; o quadro das consequências e o botão de publicar. POST-redirect-GET, sem htmx.
"""

from uuid import uuid4

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from processo_seletivo.inscricoes.application import suspensao_atos as atos
from processo_seletivo.inscricoes.domain.suspensao import MOTIVO_MINIMO
from processo_seletivo.inscricoes.infrastructure.documento_da_suspensao import (
    RETOMADA,
    SUSPENSAO,
    frases_da_retomada,
    frases_da_suspensao,
)
from processo_seletivo.interface import identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

CHAVE_DO_SUCESSO = "ato_das_inscricoes"


def _ator_e_edital(request, edital_id):
    """O ator e o Edital do escopo — ou a recusa: 404 fora, 403 dentro sem a capacidade."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None
    atos.recusar_se_desligado()
    edital = atos.edital_do_ator(ator, edital_id)
    atos.exigir_capacidade(ator)
    return ator, edital


def _por_abrir(edital):
    from processo_seletivo.inscricoes.domain.periodo import FUTURO

    periodo = atos.periodo_publicado(edital)
    return periodo if periodo is not None and periodo.estado == FUTURO else None


def _pode_retificar(edital, ator):
    from processo_seletivo.interface.acoes import pode_retificar

    return pode_retificar(edital, ator)


def _escolha_da_autoridade(edital):
    from processo_seletivo.interface.views import _escolha_da_autoridade as escolha

    return escolha(edital)


def _montar(ato, *, ator, edital, motivo, autoridade_id):
    montar = atos.previa_da_suspensao if ato == SUSPENSAO else atos.previa_da_retomada
    return montar(actor=ator, edital_id=edital.id, motivo=motivo, autoridade_id=autoridade_id)


def _publicar(ato, *, ator, edital, request):
    publicar = atos.suspender if ato == SUSPENSAO else atos.retomar
    return publicar(
        actor=ator,
        edital_id=edital.id,
        motivo=request.POST.get("motivo") or "",
        autoridade_id=request.POST.get("autoridade") or None,
        assinatura=request.POST.get("assinatura") or "",
        idempotency_key=request.POST.get("chave") or "",
        correlation_id=getattr(request, "correlation_id", ""),
    )


def _pagina(request, edital_id, ato):
    ator, edital = _ator_e_edital(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    motivo = (request.POST.get("motivo") or "").strip()
    autoridade_id = request.POST.get("autoridade") or None
    erro, previa = None, None
    # A recusa que não depende do que se escreve (nada a suspender, já suspensas, término que
    # passou) aparece antes do formulário, e o formulário não aparece (`contracts/telas.md` §3).
    impedimento = (
        atos.motivo_para_nao_suspender(edital)
        if ato == SUSPENSAO
        else atos.motivo_para_nao_retomar(edital)
    )
    acao = (request.POST.get("acao") or "") if request.method == "POST" else ""
    # **Publicar passa pelo ato mesmo com impedimento** (FR-9671): o segundo clique de um clique
    # duplo chega com a mesma chave quando a suspensão já existe, e o ato devolve o que publicou
    # antes da recusa. Sem isto, a página respondia "já estão suspensas" a quem acabou de suspender.
    if request.method == "POST" and (not impedimento or acao == "publicar"):
        try:
            if acao == "publicar":
                declarado = _publicar(ato, ator=ator, edital=edital, request=request)
                request.session[CHAVE_DO_SUCESSO] = {"ato": ato, "numero": declarado["numero"]}
                return redirect("interface:detalhe", edital.id)
            previa = _montar(
                ato, ator=ator, edital=edital, motivo=motivo, autoridade_id=autoridade_id
            )
        except DomainError as recusa:
            if recusa.status in (403, 404):
                raise
            # Com impedimento, é ele que a página diz, acima do formulário: o erro repetiria a
            # mesma frase.
            erro = None if impedimento else recusa
            if acao == "publicar" and not impedimento:
                try:
                    previa = _montar(
                        ato, ator=ator, edital=edital, motivo=motivo, autoridade_id=autoridade_id
                    )
                except DomainError:
                    previa = None
    alcance = atos.alcance(edital)
    frases = (
        (frases_da_suspensao if ato == SUSPENSAO else frases_da_retomada)(previa.conteudo)
        if previa
        else []
    )
    return marcar_como_privada(
        render(
            request,
            "interface/suspensao_das_inscricoes.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "ato": ato,
                "suspender": ato == SUSPENSAO,
                "impedimento": impedimento,
                "alcance": alcance,
                "avisados": alcance.avisados(com_enviadas=ato == SUSPENSAO),
                "avisos_saem": atos.envio_habilitado(),
                "termino": atos.termino_vigente(edital),
                # O período ainda não abriu: suspender e retomar não param nem devolvem recebimento
                # agora, e as frases da tela o dizem (FR-9672).
                "por_abrir": _por_abrir(edital),
                # A Retificação que mudou o período durante a suspensão, que o documento citará
                # (FR-9613); e o caminho para retificar quando o término já passou (FR-9612).
                "retificacao": None if ato == SUSPENSAO else atos.retificacao_da_retomada(edital),
                "pode_retificar": _pode_retificar(edital, ator),
                "motivo": motivo,
                "motivo_minimo": MOTIVO_MINIMO,
                "previa": previa,
                "frases": frases,
                "problemas": previa.problemas if previa else [],
                "erro": erro,
                "escolha_da_autoridade": _escolha_da_autoridade(edital),
                "autoridade_escolhida": (previa.autoridade_id if previa else (autoridade_id or "")),
                "chave": request.POST.get("chave") or f"ui-{uuid4().hex}",
            },
            # O POST recusado pelo impedimento responde 409, como a recusa do ato; o GET, 200.
            status=409
            if (erro is not None and erro.status == 409)
            or (impedimento and request.method == "POST")
            else 200,
        )
    )


@require_http_methods(["GET", "POST"])
def suspender(request, edital_id):
    """Suspender as inscrições (FR-9600 a FR-9605, `contracts/telas.md` §2)."""
    return _pagina(request, edital_id, SUSPENSAO)


@require_http_methods(["GET", "POST"])
def retomar(request, edital_id):
    """Retomar as inscrições (FR-9610 a FR-9615, `contracts/telas.md` §3)."""
    return _pagina(request, edital_id, RETOMADA)


@require_http_methods(["POST"])
def previa_pdf(request, edital_id, ato):
    """O PDF da prévia, com a marca PRÉVIA — composto na hora, nunca guardado (FR-9644).

    **Por POST, e não por GET**: o motivo ainda não conferido — que pode trazer o CPF que a prévia
    acabou de apontar — iria no endereço, e o endereço fica no registro de acesso do servidor e no
    histórico do navegador. O formulário da página o envia, com a autoridade, para uma aba nova.
    """
    ator, edital = _ator_e_edital(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    if ato not in (SUSPENSAO, RETOMADA):
        raise atos.nao_encontrado()
    previa = _montar(
        ato,
        ator=ator,
        edital=edital,
        motivo=request.POST.get("motivo") or "",
        autoridade_id=request.POST.get("autoridade") or None,
    )
    resposta = HttpResponse(atos.documento_da_previa(previa), content_type="application/pdf")
    resposta["Content-Disposition"] = f'inline; filename="previa-{ato}-{previa.numero}.pdf"'
    return marcar_como_privada(resposta)


def bloco_do_centro(request, ator, edital):
    """O retorno do ato e o histórico no Centro do Edital (FR-9658), ou `None`.

    O histórico é público — os documentos estão na página da seleção —, e por isso qualquer pessoa
    da gestão que vê o Edital o vê. Uma consulta, e só no Edital que já foi publicado.
    """
    if edital.status not in ("PUBLICADO", "ENCERRADO", "CANCELADO"):
        return None
    return {
        "publicado_agora": request.session.pop(CHAVE_DO_SUCESSO, None),
        "historico": atos.historico(edital),
        "retomar": _retomar_ao_lado_da_linha(ator, edital),
    }


def _retomar_ao_lado_da_linha(ator, edital):
    """O endereço de retomar, para o link ao lado de "Inscrições suspensas desde…", ou `None`.

    Só com a suspensão aberta, para quem a pratica, com a chave ligada e sem motivo de recusa: o
    término que passou não dá link — a ação, na lista, diz o porquê desabilitada.
    """
    from django.urls import reverse

    if edital.status != "PUBLICADO" or atos.suspensao_aberta(edital.id) is None:
        return None
    if not atos.habilitado() or not atos.pode_suspender(ator, edital):
        return None
    if atos.motivo_para_nao_retomar(edital):
        return None
    return reverse("interface:retomar-inscricoes", args=[edital.id])
