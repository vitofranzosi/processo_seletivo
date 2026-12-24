"""Formulário same-origin da entrada LDAP institucional (186)."""

from __future__ import annotations

import logging
import secrets

from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from processo_seletivo.interface import identidade
from processo_seletivo.seguranca import relogio
from processo_seletivo.seguranca.application.tentativas_institucionais import (
    normalizar_login,
    reservar,
)
from processo_seletivo.seguranca.autenticacao import modo_do_provedor, provedor_configurado
from processo_seletivo.seguranca.provedores.ldap_ifes import CategoriaLDAP
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.origem import origem_confiavel

logger = logging.getLogger(__name__)
VALIDADE_DO_ESTADO_SEGUNDOS = 10 * 60


def _recusa_do_estado():
    return DomainError(
        "entrada_institucional_recusada",
        "A entrada institucional não se concluiu. Volte à página de acesso e entre de novo.",
        403,
    )


def _novo_estado(request, *, proximo=None):
    estado = secrets.token_urlsafe(32)
    request.session[identidade.CHAVE_ESTADO_INSTITUCIONAL] = {
        "estado": estado,
        "emitido_em": relogio.agora().timestamp(),
        "proximo": proximo,
    }
    return estado


def _pagina(request, *, proximo=None, erro="", status=200, espera_segundos=0):
    estado = _novo_estado(request, proximo=proximo)
    resposta = render(
        request,
        "interface/entrar_institucional.html",
        {"state": estado, "erro_da_entrada": erro, "espera_segundos": espera_segundos},
        status=status,
    )
    if espera_segundos:
        resposta["Retry-After"] = str(espera_segundos)
    return resposta


def _estado_valido(request):
    ida = request.session.pop(identidade.CHAVE_ESTADO_INSTITUCIONAL, None) or {}
    esperado = str(ida.get("estado") or "")
    recebido = str(request.POST.get("state") or "")
    emitido = ida.get("emitido_em")
    if not esperado or not secrets.compare_digest(esperado, recebido) or emitido is None:
        raise _recusa_do_estado()
    idade = relogio.agora().timestamp() - float(emitido)
    if idade < 0 or idade >= VALIDADE_DO_ESTADO_SEGUNDOS:
        raise _recusa_do_estado()
    return ida


def _suspensa(autenticada):
    from processo_seletivo.seguranca.application.suspensao import suspensao_aberta
    from processo_seletivo.seguranca.models import IdentidadeExterna

    externa = IdentidadeExterna.objects.filter(
        provedor=autenticada.provedor, identificador=autenticada.identificador
    ).first()
    return externa is not None and suspensao_aberta(externa.pessoa_id) is not None


@require_http_methods(["GET", "POST"])
def entrar(request):
    provedor = provedor_configurado()
    if provedor is None:
        return render(request, "interface/sem_autenticacao.html", status=503)
    if modo_do_provedor(provedor) != "credenciais":
        if request.method != "GET":
            return render(request, "interface/sem_autenticacao.html", status=503)
        # O contrato redirecionado da 106 permanece exatamente no módulo que já o implementava.
        from processo_seletivo.interface.views import entrar_institucional

        return entrar_institucional(request)

    if request.method == "GET":
        proximo = identidade.destino_seguro(request, request.GET.get("proximo"))
        return _pagina(request, proximo=proximo)

    ida = _estado_valido(request)
    login = normalizar_login(request.POST.get("login", ""))
    senha = request.POST.get("senha", "")
    if not login or not senha or len(senha) > 1024:
        return _pagina(
            request,
            proximo=ida.get("proximo"),
            erro="Não foi possível entrar com os dados informados.",
            status=422,
        )

    reserva = reservar(login=login, origem=origem_confiavel(request))
    if not reserva.aceita:
        logger.warning(
            "Limite da entrada LDAP institucional atingido",
            extra={
                "operation": "gestao.entrada_ldap",
                "code": "limite",
                # O campo que o `JsonFormatter` publica desde a 010; outro nome sumia do log.
                "retryAfter": reserva.espera_segundos,
            },
        )
        return _pagina(
            request,
            proximo=ida.get("proximo"),
            erro="Há tentativas demais agora. Aguarde e tente novamente.",
            status=429,
            espera_segundos=reserva.espera_segundos,
        )

    resultado = provedor.autenticar(login=login, senha=senha)
    if resultado.categoria == CategoriaLDAP.AUTENTICADA and resultado.identidade is not None:
        pessoa = identidade.entrar_institucional(
            request,
            resultado.identidade,
            correlation_id=getattr(request, "correlation_id", ""),
        )
        if pessoa is None:
            if _suspensa(resultado.identidade):
                raise DomainError(
                    "acesso_suspenso",
                    "Seu acesso à gestão está suspenso. Peça a reativação ao administrador "
                    "institucional.",
                    403,
                )
            return _pagina(
                request,
                proximo=ida.get("proximo"),
                erro="Não foi possível entrar com os dados informados.",
                status=422,
            )
        from processo_seletivo.interface.views_formalizacao import destino_da_entrada

        # O setor com trabalho pendente cai em Minhas atividades (218, FR-12244).
        return redirect(
            ida.get("proximo")
            or destino_da_entrada(identidade.ator_da_sessao(request), reverse("interface:lista"))
        )

    if resultado.categoria == CategoriaLDAP.RECUSADA:
        return _pagina(
            request,
            proximo=ida.get("proximo"),
            erro="Não foi possível entrar com os dados informados.",
            status=422,
        )
    return _pagina(
        request,
        proximo=ida.get("proximo"),
        erro=(
            "A autenticação institucional está temporariamente indisponível. "
            "Tente novamente mais tarde."
        ),
        status=503,
    )
