"""As telas do convite: a de quem convida e a de quem foi convidado (233).

**A de quem convida é da gestão**, com a moldura dela. **A do convidado não é**: ele não tem conta,
e o que o identifica é o código que chega ao e-mail do convite.
"""

from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from processo_seletivo.captacao import acesso, convites, mensagem
from processo_seletivo.captacao.models import ConviteParaAcompanhar
from processo_seletivo.captacao.views import exigir_ligada
from processo_seletivo.identidade.application import desafio
from processo_seletivo.identidade.application.mensagem import enviar_codigo
from processo_seletivo.identidade.domain.codigo import formato_aceitavel
from processo_seletivo.identidade.models import (
    TETO_DE_TENTATIVAS,
    VALIDADE_EM_MINUTOS,
    DesafioDeAcesso,
)
from processo_seletivo.interface import identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada
from processo_seletivo.shared.origem import origem_confiavel

FINALIDADE = DesafioDeAcesso.Finalidade.ACOMPANHAR
CHAVE_DO_FEITO = "acompanhamento_feito"


# --- Quem convida ---------------------------------------------------------------------------------


@require_http_methods(["GET", "POST"])
def quem_acompanha(request, edital_id):
    """Quem tem acesso a este Edital, e o formulário que dá acesso a mais alguém."""
    exigir_ligada()
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital, _ = convites.edital_de_quem_convida(ator, edital_id)
    agora = timezone.now()
    erro, digitado = None, {}
    if request.method == "POST":
        digitado = {"nome": request.POST.get("nome", ""), "email": request.POST.get("email", "")}
        try:
            convite = convites.convidar(
                ator=ator,
                edital_id=edital.pk,
                agora=agora,
                correlation_id=getattr(request, "correlation_id", ""),
                **digitado,
            )
        except DomainError as recusa:
            erro = recusa
        else:
            return _enviar_e_voltar(request, edital, convite, agora)
    periodo = convites.periodos([edital.pk], agora).get(edital.pk)
    contexto = {
        "edital": edital,
        "processo": edital.processo,
        "aceita": periodo is not None and convites.ainda_se_acompanha(periodo, agora),
        "termina": convites.fim_do_acesso(periodo) if periodo else None,
        "vigentes": convites.vigentes().filter(edital=edital).order_by("nome", "email_canonico"),
        "retirados": ConviteParaAcompanhar.objects.filter(
            edital=edital, retirado_em__isnull=False
        ).order_by("-retirado_em"),
        "feito": request.session.pop(CHAVE_DO_FEITO, None),
        "erro": erro,
        "digitado": digitado,
    }
    resposta = render(
        request, "captacao/quem_acompanha.html", contexto, status=erro.status if erro else 200
    )
    return marcar_como_privada(resposta)


def _enviar_e_voltar(request, edital, convite, agora):
    saiu = mensagem.enviar(convite, agora)
    request.session[CHAVE_DO_FEITO] = {
        "gesto": "enviado" if saiu else "nao_enviado",
        "email": convite.email_canonico,
    }
    return redirect("interface:central-de-captacao-quem-acompanha", edital.pk)


@require_POST
def reenviar(request, edital_id, convite_id):
    exigir_ligada()
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital, _ = convites.edital_de_quem_convida(ator, edital_id)
    convite = convites.do_edital(edital, convite_id)
    agora = timezone.now()
    if not convites.aceita_convite(edital, agora):
        raise convites.nao_encontrado()
    return _enviar_e_voltar(request, edital, convite, agora)


@require_POST
def retirar(request, edital_id, convite_id):
    exigir_ligada()
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    convite = convites.retirar(
        ator=ator,
        edital_id=edital_id,
        convite_id=convite_id,
        agora=timezone.now(),
        correlation_id=getattr(request, "correlation_id", ""),
    )
    request.session[CHAVE_DO_FEITO] = {"gesto": "retirado", "email": convite.email_canonico}
    return redirect("interface:central-de-captacao-quem-acompanha", edital_id)


# --- Quem foi convidado ---------------------------------------------------------------------------


def mascarar(email):
    """`m•••@exemplo.br`: quem recebeu o link encaminhado não lê o endereço inteiro."""
    conta, _, dominio = email.partition("@")
    return f"{conta[:1]}•••@{dominio}"


def _convite(convite_id):
    convite = ConviteParaAcompanhar.objects.filter(pk=convite_id).first()
    if convite is None:
        raise convites.nao_encontrado()
    return convite


def _tela(request, convite, **contexto):
    resposta = render(
        request,
        "captacao/convite.html",
        {
            "convite": convite,
            "para": mascarar(convite.email_canonico),
            "validade": VALIDADE_EM_MINUTOS,
            "dias": acesso.VALIDADE_DO_CODIGO.days,
            **contexto,
        },
    )
    return marcar_como_privada(resposta)


def _ja_abre(request, guardado, alcance, agora):
    """Se este aparelho já vê o Edital do link; o reconvidado, só depois de outro código."""
    confirmacao = acesso.confirmacao_guardada(request)
    if confirmacao is None or confirmacao.convite.email_canonico != guardado.email_canonico:
        return False
    abertos = confirmacao.editais(agora)
    return bool(abertos) and (guardado.edital_id in abertos or guardado.edital_id not in alcance)


def _tem_codigo_a_usar(guardado, agora):
    ultimo = (
        DesafioDeAcesso.objects.filter(
            email_canonico=guardado.email_canonico, finalidade=FINALIDADE
        )
        .order_by("-criado_em")
        .first()
    )
    return (
        ultimo is not None
        and ultimo.envio != DesafioDeAcesso.Envio.NAO_ENVIADO
        and ultimo.consumido_em is None
        and ultimo.expira_em > agora
        and ultimo.tentativas_codigo < TETO_DE_TENTATIVAS
    )


@require_http_methods(["GET", "POST"])
def convite(request, convite_id):
    """O link do e-mail: abrir não envia nada; o código sai no botão (FR-13504)."""
    exigir_ligada()
    guardado = _convite(convite_id)
    agora = timezone.now()
    alcance = convites.editais_do_email(guardado.email_canonico, agora)
    if not alcance:
        return _tela(request, guardado, terminou=True)
    if request.method == "GET":
        if _ja_abre(request, guardado, alcance, agora):
            return redirect("interface:central-de-captacao")
        return _tela(request, guardado)
    # Sem alvo: o que o código prova é o e-mail, e não um dos convites dele (D-001).
    recibo, codigo = desafio.solicitar(
        email_canonico=guardado.email_canonico,
        finalidade=FINALIDADE,
        origem=origem_confiavel(request),
    )
    if recibo.bloqueio is not None and recibo.bloqueio.e_teto:
        minutos = -(-recibo.bloqueio.segundos // 60)
        return _tela(request, guardado, teto=minutos)
    if recibo.bloqueio is not None and not _tem_codigo_a_usar(guardado, agora):
        # O último já foi usado, esgotou as tentativas ou nem saiu: dizer "enviamos" seria mentira.
        return _tela(request, guardado, espera=recibo.bloqueio.segundos)
    if recibo.bloqueio is None:
        saiu = enviar_codigo(
            para=guardado.email_canonico,
            codigo=codigo,
            finalidade=FINALIDADE,
            pedido_id=recibo.desafio_id,
        )
        desafio.registrar_envio(recibo, saiu)
        if not saiu:
            return _tela(request, guardado, nao_saiu=True)
    # Na espera de um minuto entre pedidos, o código anterior continua valendo: a tela é a mesma.
    return redirect("interface:central-de-captacao-convite-codigo", guardado.pk)


@require_http_methods(["GET", "POST"])
def convite_codigo(request, convite_id):
    exigir_ligada()
    guardado = _convite(convite_id)
    agora = timezone.now()
    if not convites.editais_do_email(guardado.email_canonico, agora):
        return _tela(request, guardado, terminou=True)
    if request.method == "GET":
        return _tela(request, guardado, pede_codigo=True)
    digitado = request.POST.get("codigo", "")
    if not formato_aceitavel(digitado):
        return _tela(request, guardado, pede_codigo=True, erro="O código tem seis dígitos.")
    autorizado = desafio.validar(
        email_canonico=guardado.email_canonico,
        finalidade=FINALIDADE,
        codigo=digitado,
    )
    if autorizado is None:
        estado = desafio.estado_atual(email_canonico=guardado.email_canonico, finalidade=FINALIDADE)
        erro = (
            f"Código incorreto. Tentativas restantes: {estado.tentativas_restantes}."
            if estado.motivo == desafio.CODIGO_ERRADO
            else "Este código não vale mais. Peça outro."
        )
        return _tela(request, guardado, pede_codigo=True, erro=erro)
    # Em todos os convites dele: é o e-mail que se provou, e a equipe de cada Edital quer saber.
    convites.vigentes().filter(email_canonico=guardado.email_canonico).update(entrou_em=agora)
    return acesso.guardar_convite(redirect("interface:central-de-captacao"), guardado, agora)


@require_POST
def sair(request):
    """O computador emprestado: esquece o convite neste aparelho, e pede o código de novo."""
    exigir_ligada()
    confirmacao = acesso.confirmacao_guardada(request)
    destino = (
        redirect("interface:central-de-captacao-convite", confirmacao.convite.pk)
        if confirmacao
        else redirect("interface:central-de-captacao")
    )
    return acesso.esquecer_convite(destino)
