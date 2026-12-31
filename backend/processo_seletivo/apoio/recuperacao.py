"""A página de recuperar o acesso, no Apoio ao atendimento (237, D-007).

**Página própria, e não um botão na da pessoa**: aquela só lê (FR-13803 da `236`), e esta tem duas
permissões que não são a de consultar. Uma rota, com o ato no formulário; os atos moram em
`identidade/application/recuperacao.py`, porque é a conta que muda, e não um registro do apoio.

O e-mail vai no corpo do formulário, e nunca no endereço da página.
"""

from uuid import UUID

from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_http_methods

from processo_seletivo.apoio.application import consulta, procura
from processo_seletivo.apoio.application import pessoa as da_pessoa
from processo_seletivo.identidade.application import recuperacao
from processo_seletivo.identidade.models import RecuperacaoDeAcesso
from processo_seletivo.inscricoes.domain.pessoais import mascarar_cpf
from processo_seletivo.interface import identidade
from processo_seletivo.portal.arquivos import ArquivoIndisponivel, copia_verificada, entregar
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

BASE_DO_PEDIDO = base_de_permissao("registrar a recuperação de acesso de candidato")
BASE_DA_APROVACAO = base_de_permissao("aprovar a recuperação de acesso de candidato")

#: As recusas que não são de quem preencheu: sem permissão, ou de outra unidade.
_DE_ACESSO = (403, 404)


def pode_abrir(ator) -> bool:
    return ator.can(recuperacao.PEDIR) or ator.can(recuperacao.APROVAR)


@require_http_methods(["GET", "POST"])
def recuperar(request, conta_id):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    require_authorization_base(
        ator.can(consulta.CONSULTAR) and pode_abrir(ator),
        bases=[BASE_DO_PEDIDO, BASE_DA_APROVACAO],
    )
    conta = procura.conta_ao_alcance(ator, conta_id)
    recusa = None
    if request.method == "POST":
        try:
            _praticar(request, ator, conta)
        except DomainError as erro:
            if erro.status in _DE_ACESSO:
                raise
            recusa = erro
        else:
            return redirect("interface:apoio-recuperar", conta_id=conta.pk)
    consulta.registrar(ator, conta)
    return marcar_como_privada(
        render(
            request,
            "interface/apoio/recuperar.html",
            _contexto(request, ator, conta, recusa),
            status=409 if recusa else 200,
        )
    )


@require_http_methods(["GET"])
def requerimento(request, conta_id, recuperacao_id):
    """O requerimento assinado, conferido antes de sair um byte (240, FR-14204 a FR-14206).

    `?baixar=1` entrega o original para o validador do ITI: aberto no navegador, serve para ler.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    require_authorization_base(
        ator.can(consulta.CONSULTAR) and pode_abrir(ator),
        bases=[BASE_DO_PEDIDO, BASE_DA_APROVACAO],
    )
    conta = procura.conta_ao_alcance(ator, conta_id)
    registro = recuperacao.requerimento_ao_alcance(ator, conta, recuperacao_id)
    if registro is None:
        raise procura.nao_encontrado()
    try:
        copia, calculado = copia_verificada(registro)
    except ArquivoIndisponivel:
        raise _nao_entregue(ator, registro, "O arquivo não foi encontrado.") from None
    if calculado != registro.content_hash:
        copia.close()
        raise _nao_entregue(ator, registro, "O arquivo não é mais o que foi recebido.")
    recuperacao.registrar_abertura(ator, registro)
    return entregar(registro, anexo=bool(request.GET.get("baixar")), verificado=copia)


def _nao_entregue(ator, registro, falha):
    recuperacao.registrar_abertura(ator, registro, falha=falha)
    return DomainError(
        "requerimento_indisponivel",
        f"{falha} A falha foi registrada. Avise a equipe técnica do GPS.",
        409,
    )


def _praticar(request, ator, conta):
    acao = request.POST.get("acao")
    if acao == "pedir":
        return recuperacao.pedir(
            ator,
            conta,
            email=request.POST.get("email", ""),
            prova=request.POST.get("prova", ""),
            recebido_em=_instante(request.POST.get("recebido_em", "")),
            motivo=request.POST.get("motivo", ""),
            requerimento=request.FILES.get("requerimento"),
        )
    # O identificador diz sobre qual o ato recai: o de uma página antiga não alcança o pedido novo.
    escolhida = conta.recuperacoes.filter(pk=_uuid(request.POST.get("recuperacao"))).first()
    if escolhida is None:
        raise procura.nao_encontrado()
    if acao == "aprovar":
        return recuperacao.aprovar(ator, escolhida.pk)
    if acao == "encerrar":
        return recuperacao.encerrar(ator, escolhida.pk, motivo=request.POST.get("encerramento", ""))
    raise procura.nao_encontrado()


def _contexto(request, ator, conta, recusa):
    agora = timezone.now()
    lida = da_pessoa.ler(ator, conta)
    # As de outra unidade não aparecem: o pedido traz o motivo que ela escreveu.
    todas = [
        {"registro": item, "situacao": item.situacao(agora)}
        for item in conta.recuperacoes.filter(institution_scope=ator.institution_scope).order_by(
            "-pedido_em"
        )
    ]
    aberta = next((i for i in todas if i["registro"].em_aberto(agora)), None)
    impedimento = recuperacao.impedimento(conta, ator.institution_scope)
    return {
        "pessoa": lida,
        "conta": conta,
        "cpf": mascarar_cpf(conta.cpf_normalizado) if conta.cpf_normalizado else "",
        "prazos": [item.frase for s in lida.situacoes for item in s.prazos],
        "aberta": aberta,
        "terminadas": [item for item in todas if item is not aberta],
        "impedimento": impedimento,
        "sem_inscricao": impedimento == recuperacao.SEM_INSCRICAO_ENVIADA,
        "provas": RecuperacaoDeAcesso.Prova.choices,
        "pode_pedir": ator.can(recuperacao.PEDIR),
        "pode_aprovar": ator.can(recuperacao.APROVAR),
        "e_quem_pediu": aberta is not None and aberta["registro"].pedido_por == ator.subject,
        "recusa": recusa,
        "digitado": request.POST if recusa else {},
        "agora_no_campo": timezone.localtime(agora).strftime("%Y-%m-%dT%H:%M"),
    }


def _instante(texto):
    """O dia e a hora do campo, no fuso da instituição; `None` se não se lê."""
    try:
        lido = parse_datetime((texto or "").strip())
    except ValueError:
        return None
    if lido is None:
        return None
    return timezone.make_aware(lido) if timezone.is_naive(lido) else lido


def _uuid(valor):
    try:
        return UUID(str(valor)) if valor else None
    except ValueError:
        return None
