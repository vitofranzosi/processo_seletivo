"""A página "Assistente do Edital" da administração institucional (170; 252).

**No molde de Unidades da `110`** (R-10): o ator do nível institucional com a permissão, depois a
recusa da sessão de demonstração, as duas antes de ler qualquer coisa; a confirmação que mostra a
consequência e pede o motivo, e o caso de uso, que confere tudo de novo
(`duvidas/application/habilitacao.py`). A tela é a segunda barreira, e não a primeira (FR-7511).

**A página não chama o modelo** (FR-7502, FR-15639). Desde a `252` o serviço de IA se configura por
aqui, nas páginas de `servico_de_ia.py`, e esta abre com a situação dele e o próximo passo. O
serviço do ambiente, que só existe fora de produção, continua aparecendo só para leitura.
"""

from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from processo_seletivo.duvidas.application import habilitacao
from processo_seletivo.duvidas.domain import habilitacao as nomes
from processo_seletivo.duvidas.infrastructure.inferencia import parametros_configurados
from processo_seletivo.ia.domain import nomes as nomes_da_ia
from processo_seletivo.interface import identidade, servico_de_ia
from processo_seletivo.shared.api.problems import DomainError

ATOS = {"habilitar": True, "desabilitar": False}
# O que a página diz depois de um ato. O texto é daqui, e nunca do endereço.
FEITOS = {
    "habilitado": "Assistente habilitado.",
    "desabilitado": "Assistente desabilitado. Nenhuma pergunta nova chega ao modelo.",
    "configurado": "Serviço de IA configurado. Ele já vale para a próxima pergunta.",
    "chave": "Chave substituída. A anterior foi apagada do GPS.",
    "limites": "Limites do serviço de IA mudados.",
}


def _ator(request):
    """O Administrador institucional na entrada institucional, ou a recusa que diz o que falta."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None
    habilitacao.exigir_permissao(ator)
    if identidade.resolucao_institucional(request).pessoa is None:
        raise DomainError(
            nomes.SO_ENTRADA_INSTITUCIONAL,
            "A habilitação do assistente é da entrada institucional; a demonstração não a alcança.",
            403,
        )
    return ator


def _faltas(configuracao):
    return [nomes.FALTAS[falta] for falta in configuracao["faltas"]]


@require_http_methods(["GET"])
def pagina(request):
    """A configuração, o piloto, os Editais, os requisitos e o histórico (contracts/tela.md)."""
    return mostrar(request)


def _historico(dados):
    """Os atos do assistente e os do serviço de IA numa linha do tempo só (252)."""
    do_assistente = [
        {
            "quando": ato.criado_em,
            "ato": "Assistente habilitado" if ato.habilitada else "Assistente desabilitado",
            "onde": f"Página pública do Edital {ato.edital.number}/{ato.edital.year}"
            if ato.edital
            else "Equipe da gestão",
            "quem": ato.autor,
            "motivo": ato.motivo,
        }
        for ato in dados["historico"]
    ]
    return sorted(
        [*do_assistente, *servico_de_ia.atos()], key=lambda ato: ato["quando"], reverse=True
    )


def _abertura():
    return [
        {
            "nome": grupo,
            "itens": [item for item in nomes.REQUISITOS_DA_ABERTURA if item.quem == grupo],
        }
        for grupo in nomes.GRUPOS_DA_ABERTURA
    ]


def mostrar(request, *, recusa=None):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    dados = habilitacao.ler(ator)
    editais_abertos = sum(item.habilitado and item.tem_pagina_publica for item in dados["editais"])
    return render(
        request,
        "interface/habilitacao_do_assistente.html",
        {
            **dados,
            "faltas": _faltas(dados["configuracao"]),
            "servico": servico_de_ia.leitura(),
            "geracao": parametros_configurados(),
            "pode_administrar_o_servico": ator.can(nomes_da_ia.ADMINISTRAR),
            "piloto_habilitado": dados["piloto"] is not None and dados["piloto"].habilitada,
            "editais_abertos": 0 if dados["em_producao"] else editais_abertos,
            "abertura": _abertura(),
            "cumpridos": len(nomes.REQUISITOS_DA_ABERTURA) - len(nomes.PENDENTES_DA_ABERTURA),
            "pendentes": len(nomes.PENDENTES_DA_ABERTURA),
            "historico": _historico(dados),
            "feito": FEITOS.get(request.GET.get("feito", ""), ""),
            "recusa": recusa,
        },
        status=recusa.status if recusa is not None else 200,
    )


def _confirmacao(request, *, frente, edital_id=None, ato):
    if ato not in ATOS:
        raise Http404
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    habilitar = ATOS[ato]
    erro, status = None, 200
    if request.method == "POST":
        funcao = habilitacao.habilitar if habilitar else habilitacao.desabilitar
        try:
            funcao(
                ator,
                frente=frente,
                edital_id=edital_id,
                motivo=request.POST.get("motivo", ""),
                correlation_id=getattr(request, "correlation_id", ""),
            )
        except DomainError as recusa:
            if recusa.status in (403, 404):
                raise
            erro, status = recusa, recusa.status
        else:
            feito = "habilitado" if habilitar else "desabilitado"
            return redirect(f"{reverse('interface:administracao-do-assistente')}?feito={feito}")
    # A conferência repete o que o ato recusaria, e a confirmação só oferece o botão quando nada
    # recusa: em produção, sem configuração, ou com o estado mudado, ela diz por quê (UX-811).
    edital, recusa = None, None
    try:
        edital = habilitacao.conferir(ator, frente=frente, edital_id=edital_id, habilitar=habilitar)
    except DomainError as conferida:
        if conferida.status in (403, 404):
            raise
        recusa = conferida
    if recusa is not None:
        erro, status = recusa, recusa.status
    if edital is None and frente == nomes.PAGINA_PUBLICA:
        from processo_seletivo.processos.models import Edital

        edital = Edital.objects.filter(id=edital_id).first()
    return render(
        request,
        "interface/habilitacao_do_assistente_confirmacao.html",
        {
            "frente": frente,
            "edital": edital,
            "habilitar": habilitar,
            "ato": ato,
            "motivo": request.POST.get("motivo", ""),
            "erro": erro,
            "pode_confirmar": recusa is None,
            "requisitos": nomes.PENDENTES_DA_ABERTURA
            if erro is not None and erro.code == nomes.ABERTURA_PUBLICA_EM_PRODUCAO
            else (),
        },
        status=status,
    )


@require_http_methods(["GET", "POST"])
def piloto(request, ato):
    return _confirmacao(request, frente=nomes.PILOTO, ato=ato)


@require_http_methods(["GET", "POST"])
def pagina_publica(request, edital_id, ato):
    return _confirmacao(request, frente=nomes.PAGINA_PUBLICA, edital_id=edital_id, ato=ato)
