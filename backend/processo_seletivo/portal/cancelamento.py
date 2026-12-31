"""As telas do cancelamento da inscrição pela titular (190).

Quatro rotas, e a ordem delas é a do cuidado que o ato pede (FR-9211 a FR-9213):

1. **As consequências** (`cancelar`): o `GET` mostra o que vai acontecer e não altera nada; o `POST`
   guarda o motivo escolhido e pede o código, que vai para a credencial principal da conta.
2. **A confirmação** (`confirmar`): o código, a declaração de ciência e o botão "Cancelar minha
   inscrição". Só o `POST` daqui produz efeito, e só com os três.
3. **O resultado** (`cancelada`): o instante, os dois comprovantes e o caminho para nova inscrição.
4. **O comprovante de cancelamento** (`comprovante_em_pdf`), em PDF/A.

A tela não é fronteira de segurança: titularidade, prazo e código são conferidos de novo pelo
comando, sob trava (`inscricoes/application/cancelamento.py`). Esconder o botão fora do prazo é
cortesia; a recusa é do servidor.
"""

from contextlib import nullcontext

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.apoio.application import tentativas
from processo_seletivo.apoio.domain.nomes import CANCELAR_INSCRICAO
from processo_seletivo.inscricoes.application import cancelamento as nucleo
from processo_seletivo.inscricoes.application.mensagem import enviar_aviso_de_cancelamento
from processo_seletivo.inscricoes.application.suspensao import suspensao_aberta
from processo_seletivo.inscricoes.domain.autenticidade import (
    codigo_de_verificacao_do_cancelamento,
)
from processo_seletivo.inscricoes.domain.periodo import (
    SUSPENSO,
    periodo_de_inscricoes,
    recebe_inscricoes,
)
from processo_seletivo.inscricoes.infrastructure import comprovante_pdf
from processo_seletivo.inscricoes.models import CancelamentoDaInscricao, Inscricao
from processo_seletivo.portal import identidade as identidade_do_candidato
from processo_seletivo.portal import views
from processo_seletivo.publicacoes.application import atendimento as atendimento_do_edital
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada, resposta_privada
from processo_seletivo.unidades.application import identificacao

#: O motivo escolhido nas consequências, à espera da confirmação. Por inscrição: duas abas com duas
#: inscrições não trocam o motivo uma da outra.
CHAVE_DO_MOTIVO = "portal_cancelamento_motivo:{}"

#: O que a tela diz quando a confirmação não teve efeito, por motivo (UX-1152).
FALTA = {
    nucleo.SEM_CIENCIA: (
        "Marque a declaração de que você entende o que acontece ao cancelar. Nada foi cancelado."
    ),
    nucleo.SEM_CODIGO: "Digite o código que enviamos para o seu e-mail. Nada foi cancelado.",
}


def _da_titular(request, inscricao_id):
    """A inscrição, a identidade da sessão e a versão vigente — 404 para quem não é a titular."""
    return views._inscricao_do_titular(request, inscricao_id)


def _resumo(request, registro, versao):
    """O que identifica a inscrição nas telas e no aviso: seleção, Perfil, modalidade, protocolo."""
    aceita = registro.versao_aceita or versao
    perfil = views._perfil_legivel(views._perfil_do_conteudo(aceita.content, registro.profile_id))[
        "nome"
    ]
    return {
        "selecao": views._selecao(aceita),
        "perfil": perfil,
        # O começo comum das telas da inscrição (177) diz o Perfil por esta chave.
        "perfil_da_inscricao": perfil,
        "modalidade": views._modalidade_da_inscricao(aceita.content, registro),
        "enviada_em": registro.submitted_at,
    }


def _ao_recusado(request, registro, exc: DomainError):
    """A recusa do comando, dita na tela da inscrição — que é onde a pessoa estava (UX-1152)."""
    views._recusar(request, exc.detail)
    return redirect(reverse("portal:inscricao", args=[registro.id]))


@require_http_methods(["GET", "POST"])
@resposta_privada
def cancelar(request, inscricao_id):
    """As consequências, antes de qualquer efeito (FR-9211).

    O `POST` desta tela **não cancela**: guarda o motivo e pede o código. O que ela promete — "nada
    acontece sem a sua confirmação" — é literal.
    """
    if (ao_acesso := views._ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, _identidade, versao = _da_titular(request, inscricao_id)
    if registro.status == Inscricao.Status.CANCELADA:
        return redirect(reverse("portal:inscricao-cancelada", args=[registro.id]))
    agora = timezone.now()
    admitida = nucleo.admissao(registro, agora=agora, conteudo=versao.content)
    if not admitida.admitido:
        try:
            # Só o `POST`: abrir a página fora do prazo não é tentar cancelar.
            with (
                tentativas.observar(CANCELAR_INSCRICAO, inscricao=registro)
                if request.method == "POST"
                else nullcontext()
            ):
                nucleo.recusar(admitida)
        except DomainError as exc:
            return _ao_recusado(request, registro, exc)
    if request.method == "POST":
        motivo = request.POST.get("motivo") or nucleo.Motivo.NAO_INFORMADO
        if motivo not in nucleo.Motivo.values:
            motivo = nucleo.Motivo.NAO_INFORMADO
        request.session[CHAVE_DO_MOTIVO.format(registro.id)] = motivo
        return _pedir_codigo(request, registro)
    return render(
        request,
        "portal/cancelar.html",
        {
            "inscricao": registro,
            **_resumo(request, registro, versao),
            "fim": admitida.fim,
            # Suspensas as inscrições, cancelar é possível e inscrever-se de novo, não (194).
            "suspensao": suspensao_aberta(registro.edital_id),
            "motivos": nucleo.Motivo.choices,
            **views._mensagens(request),
        },
    )


def _pedir_codigo(request, registro):
    """Pede o código e leva à confirmação, dizendo o que aconteceu com o pedido."""
    conta = identidade_do_candidato.identidade_autenticada(request)
    try:
        recibo = nucleo.pedir_codigo(
            registro=conta, inscricao=registro, origem=views._origem(request)
        )
    except DomainError as exc:
        return _ao_recusado(request, registro, exc)
    principal = nucleo.principal_da_conta(conta)
    if recibo.bloqueio is None:
        views._avisar(
            request,
            f"Enviamos um código para {principal.email_como_informado}. Ele vale por "
            f"{views.VALIDADE_EM_MINUTOS} minutos.",
        )
    elif recibo.bloqueio.e_teto:
        views._recusar(request, views._explicar_o_teto(recibo.bloqueio))
    else:
        views._recusar(
            request,
            "Acabamos de enviar um código para o seu e-mail. Use o mais recente, ou peça outro "
            f"daqui a {views._em_minutos(recibo.bloqueio.segundos)}.",
        )
    return redirect(reverse("portal:confirmar-cancelamento", args=[registro.id]))


@require_http_methods(["GET", "POST"])
@resposta_privada
def confirmar(request, inscricao_id):
    """A confirmação: código, declaração e botão — os três, ou nada (FR-9212, FR-9213)."""
    if (ao_acesso := views._ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, identidade, versao = _da_titular(request, inscricao_id)
    if registro.status == Inscricao.Status.CANCELADA:
        return redirect(reverse("portal:inscricao-cancelada", args=[registro.id]))
    agora = timezone.now()
    admitida = nucleo.admissao(registro, agora=agora, conteudo=versao.content)
    if not admitida.admitido and request.method == "GET":
        # No `POST` quem recusa é o comando, sob trava; aqui é só não oferecer o que não vale.
        try:
            nucleo.recusar(admitida)
        except DomainError as exc:
            return _ao_recusado(request, registro, exc)
    conta = identidade_do_candidato.identidade_autenticada(request)
    principal = nucleo.principal_da_conta(conta)
    chave_do_motivo = CHAVE_DO_MOTIVO.format(registro.id)
    motivo = request.session.get(chave_do_motivo, nucleo.Motivo.NAO_INFORMADO)
    falha = ""
    if request.method == "POST":
        try:
            with tentativas.observar(CANCELAR_INSCRICAO, inscricao=registro):
                desfecho = nucleo.cancelar(
                    identidade=identidade,
                    registro=conta,
                    inscricao=registro,
                    codigo=request.POST.get("codigo", ""),
                    ciente=request.POST.get("ciente") == "sim",
                    motivo=motivo,
                    # A mesma chave em toda tentativa desta inscrição: o duplo clique e a repetição
                    # depois de um código errado caem na mesma reserva (FR-9214).
                    idempotency_key=f"cancelamento-{registro.id}-{registro.revision}",
                    correlation_id=getattr(request, "correlation_id", ""),
                    ao_concluir=lambda cancelada: _avisar_por_email(request, cancelada),
                )
        except DomainError as exc:
            if exc.status == 404:
                raise
            return _ao_recusado(request, registro, exc)
        if desfecho.recusa:
            tentativas.recusada(CANCELAR_INSCRICAO, desfecho.recusa, inscricao=registro)
        if desfecho.cancelada:
            request.session.pop(chave_do_motivo, None)
            return redirect(reverse("portal:inscricao-cancelada", args=[registro.id]))
        falha = FALTA.get(desfecho.recusa) or views._recusa_do_codigo(
            principal.email_canonico, nucleo.FINALIDADE, alvo=registro.id
        )
    resposta = render(
        request,
        "portal/cancelar_confirmar.html",
        {
            "inscricao": registro,
            **_resumo(request, registro, versao),
            "fim": admitida.fim,
            "email": principal.email_como_informado if principal else "",
            "motivo": dict(nucleo.Motivo.choices).get(motivo, ""),
            "falha": falha,
            **views._mensagens(request),
        },
        status=422 if falha else 200,
    )
    return resposta


def _avisar_por_email(request, registro):
    """O aviso a toda credencial da conta, depois do commit (FR-9217, FR-9218)."""
    conta = identidade_do_candidato.identidade_autenticada(request)
    destinatarios = [item.email_como_informado for item in conta.credenciais.all()] if conta else []
    versao = registro.versao_aceita
    dados = _resumo(request, registro, versao)
    selecao = dados["selecao"]
    cancelamento = registro.cancelamento
    periodo_fim = nucleo.admissao(registro, agora=timezone.now()).fim
    enviar_aviso_de_cancelamento(
        destinatarios=destinatarios,
        dados={
            "assinatura": identificacao.do_ato(
                views._unidade_da_versao(versao)["sigla"], registro.edital.institution_scope
            ).rotulo,
            "edital": f"{selecao['numero']}/{selecao['ano']}",
            "selecao": (
                f"{selecao['processo_titulo']} ({selecao['processo_codigo']})\n"
                f"Edital {selecao['numero']}/{selecao['ano']}"
            ),
            "protocolo": registro.protocolo,
            "perfil": dados["perfil"],
            "quando": comprovante_pdf.instante(cancelamento.cancelada_em),
            "prazo": comprovante_pdf.instante(periodo_fim) if periodo_fim else "",
            "endereco": request.build_absolute_uri(reverse("portal:inscricoes")),
            # O canal do Edital cancelado (238, FR-14041): quem não cancelou reclama a quem conduz.
            "atendimento": atendimento_do_edital.do_edital(registro.edital).canal(),
        },
        inscricao_id=registro.id,
        pessoa=registro.identity_subject,
        contato=atendimento_do_edital.contato_vigente(registro.edital_id).email,
    )


@require_http_methods(["GET"])
@resposta_privada
def cancelada(request, inscricao_id):
    """O resultado: quando, os comprovantes e o caminho para nova inscrição (FR-9220, FR-9228)."""
    if (ao_acesso := views._ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, _identidade, versao = _da_titular(request, inscricao_id)
    if registro.status != Inscricao.Status.CANCELADA:
        return redirect(reverse("portal:inscricao", args=[registro.id]))
    agora = timezone.now()
    suspensao = suspensao_aberta(registro.edital_id)
    periodo = periodo_de_inscricoes(versao.content, agora, suspensao=suspensao)
    return render(
        request,
        "portal/inscricao_cancelada.html",
        {
            "inscricao": registro,
            **_resumo(request, registro, versao),
            "cancelamento": registro.cancelamento,
            "fim": nucleo.admissao(registro, agora=agora, conteudo=versao.content).fim,
            "suspensas": periodo.estado == SUSPENSO,
            "recebe_inscricoes": recebe_inscricoes(
                status=registro.edital.status,
                conteudo=versao.content,
                agora=agora,
                suspensao=suspensao,
            ),
            **views._mensagens(request),
        },
    )


def dados_do_comprovante(request, registro):
    """Os fatos do comprovante de cancelamento — lidos do ato, e nunca do relógio (FR-9219)."""
    cancelamento = registro.cancelamento
    aceita = registro.versao_aceita
    selecao = views._selecao(aceita)
    return {
        "unidade": views._unidade_da_versao(aceita),
        "protocolo": registro.protocolo,
        "codigo_de_verificacao": codigo_de_verificacao_do_cancelamento(registro, cancelamento),
        "endereco": request.build_absolute_uri(reverse("portal:vitrine")),
        "campos": [
            ("Processo Seletivo", f"{selecao['processo_titulo']} ({selecao['processo_codigo']})"),
            ("Edital", f"{selecao['numero']}/{selecao['ano']}"),
            (
                "Perfil de Vaga",
                views._perfil_legivel(
                    views._perfil_do_conteudo(aceita.content, registro.profile_id)
                )["nome"],
            ),
            ("Concorrência", views._modalidade_da_inscricao(aceita.content, registro)),
            *views._nome_no_ato(registro, cancelamento.cancelada_em),
            ("Enviada em", comprovante_pdf.instante(registro.submitted_at)),
            ("Cancelada em", comprovante_pdf.instante(cancelamento.cancelada_em)),
            ("Motivo informado", dict(CancelamentoDaInscricao.Motivo.choices)[cancelamento.motivo]),
        ],
    }


@require_http_methods(["GET"])
def comprovante_em_pdf(request, inscricao_id):
    """O comprovante de cancelamento como arquivo, para guardar (FR-9219)."""
    registro, _identidade, _versao = _da_titular(request, inscricao_id)
    if registro.status != Inscricao.Status.CANCELADA:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    arquivo = comprovante_pdf.render_comprovante_de_cancelamento_pdf(
        dados_do_comprovante(request, registro)
    )
    resposta = HttpResponse(arquivo, content_type="application/pdf")
    resposta["Content-Disposition"] = (
        f'attachment; filename="Cancelamento {registro.protocolo}.pdf"'
    )
    return marcar_como_privada(resposta)
