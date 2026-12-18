"""A instrução do recurso numa tela própria, aberta a quem instrui, e não a quem julga (197).

**Por que existe.** O ato de instrução é da gestão da comissão: quem gere a comissão ou preside o
Processo (036, FR-527). O domínio sempre aceitou esse ato sem o papel de julgar, mas a única tela
onde ele se praticava era a peça de quem julga, que exige a permissão de julgar já na entrada. Quem
presidia sem julgar não instruía pela interface, e a saída de lhe conceder o papel de Julgador foi
recusada pelo usuário (18/12): o Julgador fica fora da cadeia de quem avaliou, e acumular os dois
desfaria a separação de funções.

**A porta é a pergunta que o ato já faz** — `pode_gerir_comissao` —, e a permissão de julgar não
aparece neste módulo. Ela não é exigida e não basta (FR-9951). Morar em módulo próprio, e não em
`views.py`, é o que torna isso visível: nada aqui importa a porta de quem julga, e a próxima pessoa
não reaproveita `_peca_para_julgar` por engano (R-001).

**A tela mostra só o que serve para escolher o que anexar** (FR-9953): a peça pelo protocolo, pelo
objeto e pela situação; o que já foi anexado; se há parecer a anexar. A fundamentação e os
documentos vão só a quem pode anexar documento, porque é a fundamentação que diz qual documento a
pessoa cita, e para anexar o parecer ela não serve (Q-INS-1 e Q-INS-2, decididas pelo usuário em
18/12). Nunca: quem recorreu, o protocolo da inscrição, o texto do parecer, a admissibilidade e a
decisão além da situação (FR-9954, FR-9955).
"""

from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.comissoes.domain.autorizacao import (
    BASES_DA_GESTAO_DA_COMISSAO,
    pode_gerir_comissao,
)
from processo_seletivo.interface import andamento, continuidade, identidade
from processo_seletivo.processos.models import Edital
from processo_seletivo.recursos.application import instruir as recursos_instruir
from processo_seletivo.recursos.application import selectors as recursos_selectors
from processo_seletivo.recursos.models import Recurso
from processo_seletivo.seguranca.application.authorization import require_authorization_base
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.canonical import canonical_sha256
from processo_seletivo.shared.http import marcar_como_privada

NADA_MAIS_A_ANEXAR = "Não há mais o que anexar a este recurso."


def _peca_para_instruir(request, recurso_id):
    """Ator, peça e base — com 404 só para o que não existe ou é de outra unidade (FR-9952).

    **O escopo vem no filtro da consulta**, e não numa comparação depois: recurso de outra unidade e
    recurso inexistente caem no mesmo `None`, e são indistinguíveis (a `FR-487` da `033`). A base
    vem depois, e a recusa dela é a formulação única das bases da gestão da comissão, que diz o que
    bastaria e a quem pedir.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None, None
    peca = (
        Recurso.objects.filter(
            pk=recurso_id, inscricao__edital__institution_scope=ator.institution_scope
        )
        .select_related(
            "inscricao",
            "inscricao__edital",
            "inscricao__edital__processo",
            "versao",
            "resultado_atacado",
            "resultado_atacado__avaliacao",
            "publicacao_atacada",
        )
        .prefetch_related("juizos", "decisoes")
        .first()
    )
    if peca is None:
        raise Http404
    base = pode_gerir_comissao(ator, peca.inscricao.edital.processo)
    require_authorization_base(base is not None, bases=BASES_DA_GESTAO_DA_COMISSAO)
    return ator, peca, base


def _edital_para_instruir(request, edital_id):
    """A mesma porta, sobre o Edital da lista."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    base = pode_gerir_comissao(ator, edital.processo)
    require_authorization_base(base is not None, bases=BASES_DA_GESTAO_DA_COMISSAO)
    return ator, edital


@require_http_methods(["GET"])
def recursos_a_instruir(request, edital_id):
    """Os recursos em curso do Edital, para escolher qual instruir (FR-9963).

    **Não registra leitura** (D-005): ela não mostra conteúdo de peça nenhuma, como a lista de quem
    julga, que também não registra.
    """
    ator, edital = _edital_para_instruir(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    return marcar_como_privada(
        render(
            request,
            "interface/recursos_a_instruir.html",
            {"edital": edital, "recursos": recursos_selectors.recursos_a_instruir(edital)},
        )
    )


@require_http_methods(["GET"])
def instrucao_do_recurso(request, recurso_id):
    """A tela de instrução de um recurso (FR-9950)."""
    ator, peca, base = _peca_para_instruir(request, recurso_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    contexto = _contexto(ator, peca)
    if contexto["em_curso"]:
        _registrar_a_leitura(request, ator, peca, base, contexto)
    contexto["instruido"] = bool(request.GET.get("instruido"))
    # O que vem depois de instruir, e a volta (198, FR-10002, FR-10005).
    edital = contexto["edital"]
    contexto["em_seguida"] = continuidade.depois_do_ato(
        contexto["instruido"],
        edital,
        ator,
        naturezas=(andamento.RECURSO, andamento.INSTRUIR),
        frente="sobre recursos",
        lista=(
            "aos recursos a instruir",
            reverse("interface:recursos-a-instruir", args=[edital.id]),
        ),
    )
    return _tela(request, contexto)


@require_http_methods(["POST"])
def instruir_recurso(request, recurso_id):
    """O ato de instrução, pela porta de quem instrui (036, FR-527; 197, R-003).

    Até a `197` ele entrava pela porta da peça, que exige a permissão de julgar; o ato confere a
    base de novo, dentro da transação, e por isso quem julgava sem a base já era recusado. A troca
    de porta não tira nada de ninguém: dá o ato a quem tem a base e não julga.

    A recusa volta **na própria tela de instrução**, com o que foi marcado e a razão (UX-1651):
    mandá-la a uma página de erro faria a pessoa refazer o caminho para descobrir o que faltava.
    """
    ator, peca, base = _peca_para_instruir(request, recurso_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        recursos_instruir.instruir(
            actor=ator,
            recurso_id=peca.id,
            parecer=request.POST.get("parecer") == "sim",
            documento_ids=request.POST.getlist("documento"),
            razao=request.POST.get("razao", ""),
            # **A chave vem do que se pede, e não do estado da peça** (036): a assinatura cobre
            # juízo e decisão, e instrução nenhuma a move. Derivada do pedido, o duplo clique
            # devolve os mesmos atos, e um pedido diferente é um ato diferente.
            idempotency_key=f"instruir-{peca.id}-{_chave_do_pedido(request)}",
            correlation_id=str(peca.id),
        )
    except DomainError as recusa:
        if recusa.status == 403 and recusa.code == "forbidden":
            raise
        peca = _peca_para_instruir(request, recurso_id)[1]
        contexto = _contexto(ator, peca)
        if contexto["em_curso"]:
            # A recusa redesenha a tela, com a fundamentação para quem a recebe: é leitura como
            # qualquer outra, e entra na trilha pela mesma regra (FR-9958).
            _registrar_a_leitura(request, ator, peca, base, contexto)
        contexto.update(
            erro=recusa.detail,
            razao=request.POST.get("razao", ""),
            marcados=set(request.POST.getlist("documento")),
            parecer_marcado=request.POST.get("parecer") == "sim",
        )
        return _tela(request, contexto, status=recusa.status)
    return redirect(f"{reverse('interface:recurso-instrucao', args=[peca.id])}?instruido=1")


def _chave_do_pedido(request):
    """O resumo do que este `POST` pede — parecer, documentos e razão, canônico e ordenado."""
    return canonical_sha256(
        {
            "parecer": request.POST.get("parecer") == "sim",
            "documentos": sorted(request.POST.getlist("documento")),
            "razao": request.POST.get("razao", ""),
        }
    )


def _contexto(ator, peca):
    """O que a tela mostra, e a quem (FR-9953). **Um lugar só decide a fundamentação** (R-009)."""
    resumo = recursos_selectors.resumo(peca)
    alcance = recursos_instruir.alcance_da_instrucao(peca)
    em_curso = not recursos_instruir.encerrado(peca)
    # Quem pode anexar documento: a base (já conferida na porta) **e** a permissão de consultar
    # inscrições, que é quem já lê os documentos do candidato. É a ela, e só a ela, que vão a
    # fundamentação e a lista de documentos (Q-INS-1 e Q-INS-2, decididas em 18/12).
    pode_anexar_documento = em_curso and ator.can(recursos_instruir.CONSULTAR_INSCRICAO)
    contexto = {
        "edital": peca.inscricao.edital,
        "peca": peca,
        # Só os três campos de que a tela precisa: o `resumo` traz também a fundamentação, o motivo
        # do juízo e a decisão, e passá-lo inteiro ao template deixaria a minimização na disciplina
        # de quem o escreve (FR-9954).
        "protocolo": resumo["protocolo"],
        "objeto": resumo["objeto"],
        "situacao_rotulo": resumo["situacao_rotulo"],
        "atos": alcance.atos,
        "em_curso": em_curso,
        "razao_do_fim": "" if em_curso else recursos_instruir.razao_do_encerramento(peca),
        "pode_anexar_documento": pode_anexar_documento,
        "fundamentacao": peca.fundamentacao if pode_anexar_documento else "",
        "sem_alcance_do_documento": "",
        "parecer_anexavel": False,
        "razao_sem_parecer": "",
        "documentos_anexaveis": (),
    }
    if em_curso:
        if not alcance.pareceres:
            contexto["razao_sem_parecer"] = recursos_instruir.razao_sem_parecer(peca)
            contexto["parecer_anexavel"] = not contexto["razao_sem_parecer"]
        if pode_anexar_documento:
            anexados = {ato.documento_id for ato in alcance.documentos}
            contexto["documentos_anexaveis"] = [
                documento
                for documento in peca.inscricao.documentos.all()
                if documento.pk not in anexados
            ]
    if em_curso and not pode_anexar_documento:
        # O que falta para anexar documento, e — só quando é verdade — que o parecer continua
        # anexável (FR-9956).
        contexto["sem_alcance_do_documento"] = (
            recursos_instruir.SEM_ALCANCE_DO_DOCUMENTO
            if contexto["parecer_anexavel"]
            else recursos_instruir.SEM_ALCANCE_DO_DOCUMENTO_SO
        )
    contexto["ha_o_que_anexar"] = contexto["parecer_anexavel"] or bool(
        contexto["documentos_anexaveis"]
    )
    # *"Não há mais o que anexar"* só para quem pode anexar documento e já anexou tudo: para quem
    # não pode, a frase do que falta continua valendo depois do parecer (contrato, bloco 4).
    contexto["nada_mais_a_anexar"] = (
        NADA_MAIS_A_ANEXAR
        if em_curso and pode_anexar_documento and not contexto["ha_o_que_anexar"]
        else ""
    )
    return contexto


def _registrar_a_leitura(request, ator, peca, base, contexto):
    """Quem leu a peça para instruir, com a base e o escopo — nunca o conteúdo (FR-9958, R-005).

    Revisão nula porque nada mudou de estado: é leitura, e é o padrão da `031` e do acesso ao que
    foi instruído (`RECURSO_INSTRUCAO_ACESSAR`).
    """
    with command_context() as agora:
        record_event(
            actor=ator,
            permission=base.permissao,
            operation=recursos_instruir.OPERACAO_DE_LEITURA,
            aggregate=peca,
            now=agora,
            correlation_id=getattr(request, "correlation_id", ""),
            reason=recursos_instruir.motivo_da_leitura_para_instruir(
                peca,
                fundamentacao=bool(contexto["fundamentacao"]),
                documentos=len(contexto["documentos_anexaveis"]),
            ),
            new_state="",
            new_revision=None,
        )


def _tela(request, contexto, *, status=200):
    # A resposta traz a fundamentação para quem pode anexar documento, e por isso não fica no cache
    # do navegador: o mesmo cuidado da peça de quem julga (FR-105 da `018`).
    return marcar_como_privada(
        render(request, "interface/instrucao_do_recurso.html", contexto, status=status)
    )
