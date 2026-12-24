"""A página "Diagnóstico do ambiente" da administração institucional (223, contracts/tela.md).

**No molde de "Assistente do Edital"** (D-001): o ator do nível institucional com a permissão,
depois a recusa da sessão de demonstração, as duas antes de ler qualquer coisa. A regra mora nos
casos de uso de `diagnostico/application/`, que conferem tudo de novo: a tela é a segunda barreira,
e não a primeira (FR-12502).

**A página só lê** (FR-12506). Os três gestos — pedir a verificação completa, enviar a mensagem de
teste e informar o recebimento, baixar o relatório — são POST, com proteção contra requisição
forjada, e cada um grava na trilha. Abrir, recarregar ou voltar não repete nenhum (FR-12531).

**Nada de campo** (FR-12508, FR-12537): nenhum endereço, nenhum motivo, nenhum filtro. O
destinatário da mensagem de teste é lido da pessoa, e um endereço que chegue na requisição não é
lido por ninguém.

**Este módulo e `diagnostico_do_ambiente_pdf.py` são os únicos de `interface` que importam
`diagnostico`**, e `tests/test_diagnostico_e_ponta.py` os nomeia: são ponta de entrada, como um
comando — nenhum ato do certame os importa.
"""

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from processo_seletivo.diagnostico.application import (
    acesso,
    mensagem_de_teste,
    pagina,
    relatorio,
    verificacao_pedida,
)
from processo_seletivo.interface import diagnostico_do_ambiente_pdf, identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

PAGINA = "interface:diagnostico-do-ambiente"
GESTOS = ("verificado", "mensagem", "recebimento")


def _ator(request):
    """O Administrador institucional na entrada institucional, ou a recusa que diz o que falta."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None
    acesso.exigir_permissao(ator)
    if identidade.resolucao_institucional(request).pessoa is None:
        raise acesso.recusar_a_demonstracao()
    return ator


def _correlacao(request):
    return getattr(request, "correlation_id", "")


def _endereco_publico(request):
    # O endereço pelo qual a pessoa chegou, já conferido contra os endereços admitidos.
    return request.get_host()


def _desenhar(request, ator, *, recusa=None, status=200):
    """A página, com a leitura de agora — e, numa recusa, com o motivo e sem resultado novo."""
    dados = pagina.ler(ator, endereco_publico=_endereco_publico(request))
    feito = request.GET.get("feito", "") if recusa is None else ""
    resposta = pagina.resposta_do_gesto(ator, feito) if feito in GESTOS else None
    return render(
        request,
        "interface/diagnostico_do_ambiente.html",
        {**dados, "resposta": resposta, "recusa": recusa},
        status=status,
    )


def _feito(gesto):
    return redirect(f"{reverse(PAGINA)}?feito={gesto}")


@require_http_methods(["GET"])
def pagina_do_diagnostico(request):
    """O veredito, as capacidades, o detalhe, os degraus, a infraestrutura e o histórico."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    return _desenhar(request, ator)


@require_http_methods(["POST"])
def verificar(request):
    """ "Verificar tudo agora": a verificação completa da `222`, em nome de quem pediu."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        verificacao_pedida.pedir(ator, correlation_id=_correlacao(request))
    except DomainError as recusa:
        if recusa.status in (403, 404):
            raise
        # FR-12530: a página volta com o motivo, e o resultado que ela mostra é o anterior.
        return _desenhar(request, ator, recusa=recusa, status=recusa.status)
    return _feito("verificado")


@require_http_methods(["GET", "POST"])
def mensagem(request):
    """A confirmação da mensagem de teste, e o envio (contracts/mensagem-de-teste.md)."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    endereco = _endereco_publico(request)
    erro, status = None, 200
    if request.method == "POST":
        try:
            # Nenhum campo é lido: o destinatário é o da pessoa (FR-12537).
            mensagem_de_teste.enviar(
                ator, endereco_publico=endereco, correlation_id=_correlacao(request)
            )
        except DomainError as recusa:
            if recusa.status in (403, 404):
                raise
            erro, status = recusa, recusa.status
        else:
            return _feito("mensagem")
    conferida = mensagem_de_teste.conferir(ator, endereco_publico=endereco)
    # A confirmação só oferece o botão quando nada recusa; senão, diz por quê (FR-12538 a 12540).
    if conferida["recusa"] is not None:
        erro, status = conferida["recusa"], conferida["recusa"].status
    return render(
        request,
        "interface/diagnostico_do_ambiente_mensagem.html",
        {**conferida, "erro": erro, "pode_enviar": conferida["recusa"] is None},
        status=status,
    )


@require_http_methods(["POST"])
def recebimento(request, mensagem_id):
    """O segundo gesto: quem pediu a mensagem diz se ela chegou, e onde."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        mensagem_de_teste.informar_recebimento(
            ator,
            mensagem_id,
            request.POST.get("recebimento", ""),
            correlation_id=_correlacao(request),
        )
    except DomainError as recusa:
        if recusa.status in (403, 404):
            raise
        return _desenhar(request, ator, recusa=recusa, status=recusa.status)
    return _feito("recebimento")


@require_http_methods(["POST"])
def baixar_relatorio(request):
    """O relatório em PDF/A. É POST porque grava a emissão na trilha (D-011)."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    emitido = relatorio.emitir(
        ator,
        diagnostico_do_ambiente_pdf.compor,
        endereco_publico=_endereco_publico(request),
        correlation_id=_correlacao(request),
    )
    resposta = HttpResponse(emitido.conteudo, content_type="application/pdf")
    resposta["Content-Disposition"] = f'attachment; filename="{emitido.nome_do_arquivo}"'
    return marcar_como_privada(resposta)
