"""O Apoio ao atendimento: a consulta de quem responde ao e-mail do Edital (236).

**Só lê** (FR-13803). A única ação é o reenvio da confirmação da inscrição, com permissão própria.
O termo da busca pode ser um e-mail ou um CPF, e por isso vai por POST e fica na sessão: no endereço
ele ficaria no histórico do navegador e no registro de acesso do servidor (FR-13811).
"""

from uuid import UUID

from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from processo_seletivo.apoio import recuperacao
from processo_seletivo.apoio.application import causa as causas
from processo_seletivo.apoio.application import consulta, equipe, falha, linha, mensagens, procura
from processo_seletivo.apoio.application import pessoa as da_pessoa
from processo_seletivo.apoio.application import resposta as respostas
from processo_seletivo.apoio.application.retencao import dias_sem_conta
from processo_seletivo.identidade.application.endereco import endereco_da_inscricao
from processo_seletivo.inscricoes.application import confirmacao
from processo_seletivo.inscricoes.domain.pessoais import mascarar_cpf
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared import requisicao
from processo_seletivo.shared.http import marcar_como_privada
from processo_seletivo.unidades.application import identificacao

CHAVE_DO_TERMO = "apoio_termo"
CHAVE_DO_REENVIO = "apoio_reenvio"
BASE_DA_CONSULTA = base_de_permissao("consultar o Apoio ao atendimento")
BASE_DO_REENVIO = base_de_permissao("reenviar a confirmação da inscrição")


def _exigir(ator, permissao, base):
    require_authorization_base(ator.can(permissao), bases=[base])


def _desenhar(request, template, dados, status=200):
    return marcar_como_privada(render(request, template, dados, status=status))


@require_http_methods(["GET", "POST"])
def procurar(request):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    _exigir(ator, consulta.CONSULTAR, BASE_DA_CONSULTA)
    if request.method == "POST":
        request.session[CHAVE_DO_TERMO] = request.POST.get("termo", "").strip()[:254]
        return redirect("interface:apoio")
    termo = request.session.get(CHAVE_DO_TERMO, "")
    return _desenhar(
        request,
        "interface/apoio/procura.html",
        {
            "termo": termo,
            "achados": procura.procurar(ator, termo) if termo else None,
            "falha_no_envio": procura.falha_geral_no_envio(),
            "dias_de_guarda": dias_sem_conta(),
        },
    )


@require_http_methods(["GET"])
def pessoa(request, conta_id):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    _exigir(ator, consulta.CONSULTAR, BASE_DA_CONSULTA)
    conta = procura.conta_ao_alcance(ator, conta_id)
    lida = da_pessoa.ler(
        ator,
        conta,
        edital_id=_uuid(request.GET.get("edital")),
        todos=request.GET.get("todos") == "1",
    )
    consulta.registrar(ator, conta)
    return _desenhar(
        request,
        "interface/apoio/pessoa.html",
        {
            "pessoa": lida,
            "cpf": mascarar_cpf(conta.cpf_normalizado) if conta.cpf_normalizado else "",
            "blocos": [_bloco(ator, lida, cartao) for cartao in lida.cartoes],
            "exigem_acao": sum(1 for cartao in lida.cartoes if cartao.exige_acao),
            "unidade": identificacao.da_unidade(ator.institution_scope).sigla
            or ator.institution_scope,
            "editais": list({i.edital_id: i.edital for i in lida.inscricoes}.values()),
            "edital_escolhido": request.GET.get("edital", ""),
            "pode_abrir": ator.can("inscricao:consultar"),
            # A porta do percurso é a da classificação (230); a presidência a tem pelo vínculo, e
            # chega a ele pela Classificação.
            "pode_ver_percurso": ator.can("comissao:gerir") or ator.can("auditoria:consultar"),
            "reenvio": _reenvio_feito(request, conta),
            # A recuperação de quem perdeu todos os e-mails tem página e permissões próprias (237):
            # esta continua só lendo.
            "pode_recuperar": recuperacao.pode_abrir(ator),
            "recuperacao_aberta": any(
                item.em_aberto(timezone.now())
                for item in conta.recuperacoes.filter(institution_scope=ator.institution_scope)
            ),
        },
    )


def _bloco(ator, lida, cartao):
    """Uma inscrição na página: o cartão, a resposta sugerida e se cabe reenviar a confirmação."""
    inscricao = cartao.inscricao
    tentativas = (
        confirmacao.tentativas(inscricao) if inscricao.status == Inscricao.Status.SUBMETIDA else []
    )
    pendente = bool(tentativas) and not any(t.enviada for t in tentativas)
    # A trilha só diz "não enviada"; o registro do envio sabe quando nem isso se sabe.
    em_duvida = pendente and mensagens.confirmacao_em_duvida(inscricao)
    nao_saiu = pendente and not em_duvida
    return {
        "cartao": cartao,
        # Quem não consegue entrar também não recebe a resposta: ali se telefona.
        "resposta": ""
        if lida.acesso.impedida
        else respostas.da_inscricao(cartao, confirmacao_nao_saiu=nao_saiu),
        "confirmacao_nao_saiu": nao_saiu,
        "confirmacao_em_duvida": em_duvida,
        "reenviar_a": endereco_da_inscricao(inscricao) if pendente else "",
        "pode_reenviar": pendente
        and ator.can(consulta.REENVIAR)
        and inscricao.versao_aceita_id is not None,
    }


def _titulo(edital):
    """O número e o título, sem repetir o número que muitos títulos já trazem."""
    numero = f"Edital {edital.number}/{edital.year}"
    return edital.title if numero in edital.title else f"{numero} — {edital.title}"


def _uuid(valor):
    try:
        return UUID(str(valor)) if valor else None
    except ValueError:
        return None


@require_POST
def reenviar_confirmacao(request, conta_id, inscricao_id):
    """Uma nova tentativa da confirmação, ao e-mail da inscrição e só a ele (FR-13851)."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    _exigir(ator, consulta.REENVIAR, BASE_DO_REENVIO)
    conta = procura.conta_ao_alcance(ator, conta_id)
    inscricao = (
        procura.inscricoes_da_unidade(ator)
        .select_related("edital", "versao_aceita")
        .filter(pk=inscricao_id, identity_subject=conta.subject)
        .first()
    )
    if inscricao is None:
        raise procura.nao_encontrado()
    tentativa = None
    # Só depois de uma tentativa que falhou: sem nenhuma, a inscrição é anterior ao registro, e a
    # mensagem pode ter saído.
    if inscricao.versao_aceita_id is not None and confirmacao.tentativas(inscricao):
        from processo_seletivo.portal.views import dados_da_confirmacao

        tentativa = confirmacao.confirmar(
            inscricao=inscricao,
            ator=ator,
            montar_dados=lambda: dados_da_confirmacao(request, inscricao),
            correlation_id=requisicao.correlacao(),
        )
    if tentativa is not None:
        situacao = "aceita" if tentativa.enviada else "falhou"
    else:
        situacao = _porque_nao_reenviou(inscricao)
    request.session[CHAVE_DO_REENVIO] = {"conta": str(conta.pk), "situacao": situacao}
    return redirect("interface:apoio-pessoa", conta_id=conta.pk)


def _porque_nao_reenviou(inscricao):
    """Por que nada saiu, relido: `confirmar` devolve o mesmo `None` para a regra e para a falha."""
    ultima = confirmacao.ultima(inscricao)
    if ultima is None:
        return "sem_tentativa"
    if ultima.enviada:
        return "ja_saiu"
    if confirmacao.espera_para_tentar_de_novo(ultima):
        return "espere"
    return "nao_completou"


def _reenvio_feito(request, conta):
    feito = request.session.get(CHAVE_DO_REENVIO)
    if not feito or feito.get("conta") != str(conta.pk):
        return ""
    del request.session[CHAVE_DO_REENVIO]
    return feito["situacao"]


@require_http_methods(["GET"])
def endereco(request, pedido_id):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    _exigir(ator, consulta.CONSULTAR, BASE_DA_CONSULTA)
    email = procura.endereco_do_pedido(pedido_id)
    consulta.registrar(ator, consulta.EnderecoSemConta(pedido_id))
    recebidas = mensagens.do_endereco(email)
    causa = causas.do_endereco(email, recebidas)
    return _desenhar(
        request,
        "interface/apoio/endereco.html",
        {
            "endereco": email,
            "dominio_provavel": procura.dominio_provavel(email),
            "mensagens": recebidas,
            "eventos": linha.do_endereco(email),
            "causa": causa,
            "para_acrescentar": procura.so_para_acrescentar(email),
            "resposta": causas.resposta(causa),
            "dias_de_guarda": dias_sem_conta(),
        },
    )


@require_http_methods(["GET"])
def da_equipe(request, subject):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    _exigir(ator, consulta.CONSULTAR, BASE_DA_CONSULTA)
    lida = equipe.ler(ator, subject)
    if lida is None:
        raise procura.nao_encontrado()
    consulta.registrar(ator, consulta.PessoaDaEquipe(subject))
    return _desenhar(request, "interface/apoio/equipe.html", {"pessoa": lida})


@require_http_methods(["GET"])
def codigo(request, codigo):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    _exigir(ator, consulta.CONSULTAR, BASE_DA_CONSULTA)
    normalizado = requisicao.normalizar_referencia(codigo)
    lida = falha.ler(ator, normalizado) if normalizado else None
    if lida is not None:
        consulta.registrar(ator, consulta.CodigoDeReferencia(normalizado))
    return _desenhar(
        request,
        "interface/apoio/codigo.html",
        {"codigo": normalizado or codigo[:20], "falha": lida},
        status=200 if lida else 404,
    )
