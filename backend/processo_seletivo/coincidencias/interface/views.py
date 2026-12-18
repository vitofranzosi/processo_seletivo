"""Fila e ficha privadas da comissão para coincidência de CPF (182)."""

import re
from dataclasses import replace

from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.avisos.models import Aviso
from processo_seletivo.coincidencias.application import avisos as avisos_app
from processo_seletivo.coincidencias.application import decisao, instrucao, selectors
from processo_seletivo.coincidencias.application import revisao as revisao_app
from processo_seletivo.coincidencias.application.avisos import entregas_do_caso
from processo_seletivo.coincidencias.application.evidencias import (
    documentos_reaproveitaveis_do_universo,
)
from processo_seletivo.coincidencias.application.participacao import exigir_caso_vigente
from processo_seletivo.coincidencias.domain.autorizacao import pode_decidir
from processo_seletivo.coincidencias.domain.estados import EstadoDoCaso
from processo_seletivo.coincidencias.interface.arquivos import entregar_a_comissao
from processo_seletivo.coincidencias.interface.forms import (
    ConsultaCadastralForm,
    DecisaoForm,
    ManifestacaoForm,
    ReenvioForm,
    rotulo_da_identidade,
)
from processo_seletivo.coincidencias.models import ManifestacaoDoCaso
from processo_seletivo.comissoes.domain.autorizacao import perfis_da_conferencia
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import continuidade, identidade
from processo_seletivo.shared.api.problems import DomainError


def _ator(request):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None
    return ator


@require_http_methods(["GET"])
def fila(request, processo_id, edital_id):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    busca = _busca_segura(request.GET.get("q", ""))
    pagina = selectors.fila(
        ator=ator,
        processo_id=processo_id,
        edital_id=edital_id,
        pagina=request.GET.get("pagina", 1),
        busca=busca,
        estado=request.GET.get("estado", ""),
    )
    edital = (
        pagina.object_list[0].caso.edital
        if pagina.object_list
        else _edital_visivel(ator, processo_id, edital_id)
    )
    return render(
        request,
        "interface/coincidencias/fila.html",
        {
            "edital": edital,
            "processo": edital.processo,
            "pagina": pagina,
            "busca": busca,
            "estado": request.GET.get("estado", ""),
        },
    )


def _edital_visivel(ator, processo_id, edital_id):
    from processo_seletivo.processos.models import Edital

    edital = (
        Edital.objects.select_related("processo")
        .filter(pk=edital_id, processo_id=processo_id)
        .first()
    )
    if edital is None or perfis_da_conferencia(ator, edital) == set():
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return edital


def _busca_segura(valor):
    """A fila procura protocolo; uma tentativa de CPF nunca volta para HTML nem paginação."""
    busca = (valor or "").strip()[:64]
    return "" if len(re.sub(r"\D", "", busca)) == 11 else busca


def _contexto(
    caso,
    ator,
    *,
    consulta_form=None,
    manifestacao_form=None,
    decisao_form=None,
    previa=None,
    selecoes=None,
):
    inscricoes = sorted(
        caso.inscricoes_do_universo,
        key=lambda item: (item.submitted_at, item.protocolo, str(item.id)),
    )
    identidades = _identidades(caso)
    por_identidade = {item.identity_subject: item for item in identidades}
    estado = selectors.estado_do_caso(caso)
    selecionadas = {
        chave: {str(item) for item in (selecoes or {}).get(chave, ())}
        for chave in ("evidencia", "documento", "consulta", "manifestacao")
    }
    if selecoes is None and estado == EstadoDoCaso.EM_REVISAO:
        pedido = _manifestacao_de_revisao_pendente(caso)
        if pedido is not None:
            selecionadas["manifestacao"].add(str(pedido.id))
    inscricoes_apresentadas = [
        {"inscricao": item, "perfil": _rotulo_do_perfil(item)} for item in inscricoes
    ]
    solicitacoes = {}
    solicitacoes_por_identidade = {}
    for item in caso.solicitacoes.all():
        solicitacoes_por_identidade.setdefault(item.identity_subject, []).append(item)
        anterior = solicitacoes.get(item.identity_subject)
        if anterior is None or (item.solicitada_em, str(item.id)) > (
            anterior.solicitada_em,
            str(anterior.id),
        ):
            solicitacoes[item.identity_subject] = item
    instrucoes = []
    documentos_para_decisao = []
    for inscricao in identidades:
        documentos = [
            {
                "documento": documento,
                "nome": _nome_do_documento(documento),
                "rotulo_identidade": rotulo_da_identidade(inscricao),
                "selecionado": str(documento.id) in selecionadas["documento"],
            }
            for documento in documentos_reaproveitaveis_do_universo(
                inscricoes=inscricoes,
                identity_subject=inscricao.identity_subject,
            )
        ]
        documentos_para_decisao.extend(documentos)
        instrucoes.append(
            {
                "inscricao": inscricao,
                "rotulo": rotulo_da_identidade(inscricao),
                "solicitacao": solicitacoes.get(inscricao.identity_subject),
                "evidencias": [
                    evidencia
                    for solicitacao in solicitacoes_por_identidade.get(
                        inscricao.identity_subject, []
                    )
                    for evidencia in solicitacao.evidencias.all()
                ],
                "documentos": documentos,
            }
        )
    entregas = entregas_do_caso(caso)
    for entrega in entregas:
        inscricao = por_identidade.get(entrega["identidade"])
        entrega["rotulo_identidade"] = (
            rotulo_da_identidade(inscricao) if inscricao else "Identidade alcançada pelo caso"
        )
    return {
        "caso": caso,
        "edital": caso.edital,
        "processo": caso.edital.processo,
        "inscricoes": inscricoes_apresentadas,
        "identidades": identidades,
        "instrucoes": instrucoes,
        "documentos_para_decisao": documentos_para_decisao,
        "evidencias_para_decisao": [
            {
                "evidencia": evidencia,
                "selecionado": str(evidencia.id) in selecionadas["evidencia"],
            }
            for solicitacao in caso.solicitacoes.all()
            for evidencia in solicitacao.evidencias.all()
        ],
        "consultas_para_decisao": [
            {
                "consulta": consulta,
                "selecionado": str(consulta.id) in selecionadas["consulta"],
            }
            for consulta in caso.consultas.all()
        ],
        "manifestacoes_para_decisao": [
            {
                "manifestacao": manifestacao,
                "selecionado": str(manifestacao.id) in selecionadas["manifestacao"],
            }
            for manifestacao in caso.manifestacoes.all()
        ],
        "estado": estado,
        "em_revisao": estado == EstadoDoCaso.EM_REVISAO,
        # Dissolvido (190, FR-9226): o que foi registrado continua à vista, e nada novo se oferece.
        "dissolvido": estado == EstadoDoCaso.DISSOLVIDO,
        # A complementação só existe com as inscrições abertas (193, FR-9524): depois delas, o
        # candidato não tem como atendê-la, e o botão não aparece.
        "envio_aberto": selectors.periodo_do_caso(caso).aberto,
        "canceladas_do_caso": _canceladas_do_caso(caso)
        if estado == EstadoDoCaso.DISSOLVIDO
        else (),
        "consulta_form": consulta_form or ConsultaCadastralForm(),
        "manifestacao_form": manifestacao_form or ManifestacaoForm(identidades=identidades),
        "decisao_form": decisao_form or DecisaoForm(identidades=identidades),
        "previa": previa,
        "pode_decidir": pode_decidir(ator, caso.edital) is not None,
        "entregas": entregas,
    }


def _canceladas_do_caso(caso):
    """As inscrições deste CPF canceladas pela titular: o porquê de o caso ter se dissolvido."""
    return tuple(
        Inscricao.objects.filter(
            edital_id=caso.edital_id,
            cpf_normalizado=caso.cpf_normalizado,
            status=Inscricao.Status.CANCELADA,
        )
        .select_related("cancelamento")
        .order_by("cancelamento__cancelada_em", "id")
    )


def _manifestacao_de_revisao_pendente(caso, ids=()):
    """Pedido de revisão posterior à decisão vigente; é ele que a sucessora resolve (193)."""
    anterior = next(
        (item for item in caso.decisoes.all() if not hasattr(item, "sucessora")),
        None,
    )
    if anterior is None:
        return None
    escolhidas = {str(item) for item in ids}
    pedidos = [
        item
        for item in caso.manifestacoes.all()
        if item.natureza == ManifestacaoDoCaso.Natureza.REVISAO
        and item.recebida_em > anterior.decidida_em
        and (not escolhidas or str(item.id) in escolhidas)
    ]
    return min(pedidos, key=lambda item: (item.recebida_em, str(item.id)), default=None)


def _rotulo_do_perfil(inscricao):
    conteudo = inscricao.versao_aceita.content if inscricao.versao_aceita else {}
    perfil = next(
        (
            item
            for item in conteudo.get("profiles") or []
            if str(item.get("id")) == str(inscricao.profile_id)
        ),
        {},
    )
    codigo = str(perfil.get("code") or "").strip()
    nome = str(perfil.get("name") or "").strip()
    if codigo and nome:
        return f"{codigo} — {nome}"
    return codigo or nome or "Perfil registrado na versão aceita"


def _nome_do_documento(documento):
    conteudo = documento.inscricao.versao_aceita.content
    requisito = next(
        (
            item
            for item in conteudo.get("documentRequirements") or []
            if str(item.get("id")) == str(documento.requirement_id)
        ),
        {},
    )
    return str(requisito.get("name") or "Documento de identificação")


@require_http_methods(["GET", "POST"])
def detalhe(request, processo_id, edital_id, caso_id):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    caso = selectors.caso_para_ator(
        ator=ator, processo_id=processo_id, edital_id=edital_id, caso_id=caso_id
    )
    if request.method == "GET":
        contexto = _contexto(caso, ator)
        # O que vem depois do registro, e a volta ao Edital (198, FR-10002). A trilha da fila não
        # passa pelo Edital (R-015 da `198`), e por isso a volta é o único caminho até ele.
        contexto["em_seguida"] = continuidade.depois_do_ato(
            request.GET.get("feito"), contexto["edital"], ator
        )
        return render(request, "interface/coincidencias/detalhe.html", contexto)

    # Toda ação, inclusive o reenvio do aviso de abertura, que no dissolvido cobraria da candidata
    # uma identificação que já não é pedida. Os comandos recusam de novo, cada um sob sua trava.
    exigir_caso_vigente(caso.inscricoes_do_universo)
    acao = request.POST.get("acao", "")
    if acao == "consulta":
        formulario = ConsultaCadastralForm(request.POST, request.FILES)
        if formulario.is_valid():
            instrucao.registrar_consulta(
                ator=ator,
                caso=caso,
                resultado=formulario.cleaned_data["resultado"],
                referencia_de_autenticidade=formulario.cleaned_data["referencia_de_autenticidade"],
                comprovante=formulario.cleaned_data["comprovante"],
            )
            return _feito(caso, "consulta")
        return render(
            request,
            "interface/coincidencias/detalhe.html",
            _contexto(caso, ator, consulta_form=formulario),
            status=422,
        )
    if acao == "manifestacao":
        formulario = ManifestacaoForm(request.POST, identidades=_identidades(caso))
        if formulario.is_valid():
            instrucao.registrar_manifestacao(
                ator=ator,
                caso=caso,
                identity_subject=formulario.cleaned_data["identidade"],
                natureza=formulario.cleaned_data["natureza"],
                resumo_do_contato=formulario.cleaned_data["resumo"],
                recebida_em=formulario.cleaned_data["recebida_em"],
            )
            return _feito(caso, "manifestacao")
        return render(
            request,
            "interface/coincidencias/detalhe.html",
            _contexto(caso, ator, manifestacao_form=formulario),
            status=422,
        )
    if acao == "complemento":
        instrucao.solicitar_complementacao(
            ator=ator,
            caso=caso,
            identity_subject=request.POST.get("identidade", ""),
        )
        return _feito(caso, "complemento")
    if acao == "reenviar":
        formulario = ReenvioForm(request.POST)
        if formulario.is_valid():
            aviso = Aviso.objects.filter(
                pk=formulario.cleaned_data["aviso"], caso_de_cpf=caso
            ).first()
            if aviso is None:
                raise DomainError("not_found", "Recurso não encontrado.", 404)
            avisos_app.reenviar(
                ator=ator,
                aviso=aviso,
                solicitado_em=timezone.now(),
                justificativa=formulario.cleaned_data["justificativa"],
                idempotency_key=formulario.cleaned_data["chave_idempotencia"],
            )
            return _feito(caso, "reenvio")
        return render(
            request,
            "interface/coincidencias/detalhe.html",
            _contexto(caso, ator),
            status=422,
        )
    if acao in {"previa", "confirmar"}:
        identidades = _identidades(caso)
        formulario = DecisaoForm(request.POST, identidades=identidades)
        selecoes = _selecoes_do_post(request)
        if formulario.is_valid():
            atual = decisao.preparar(
                ator=ator,
                caso=caso,
                conclusoes=formulario.conclusoes(),
                fundamentacao=formulario.cleaned_data["fundamentacao"],
                evidencia_ids=selecoes["evidencia"],
                documento_ids=selecoes["documento"],
                consulta_ids=selecoes["consulta"],
                manifestacao_ids=selecoes["manifestacao"],
            )
            if acao == "confirmar":
                esperada = replace(
                    atual,
                    revisao_do_caso=formulario.cleaned_data["revisao_do_caso"],
                    assinatura=formulario.cleaned_data["assinatura"],
                    versao_id=formulario.cleaned_data["versao_id"],
                )
                if selectors.estado_do_caso(caso) == EstadoDoCaso.EM_REVISAO:
                    pedido = _manifestacao_de_revisao_pendente(caso, selecoes["manifestacao"])
                    if pedido is None:
                        raise DomainError(
                            "review_request_required",
                            "Selecione a manifestação de revisão que esta decisão responde.",
                            422,
                        )
                    revisao_app.confirmar(
                        ator=ator,
                        caso=caso,
                        manifestacao=pedido,
                        previa=esperada,
                        fundamentacao=formulario.cleaned_data["fundamentacao"],
                        evidencia_ids=selecoes["evidencia"],
                        documento_ids=selecoes["documento"],
                        consulta_ids=selecoes["consulta"],
                        manifestacao_ids=selecoes["manifestacao"],
                    )
                else:
                    decisao.confirmar(
                        ator=ator,
                        caso=caso,
                        previa=esperada,
                        fundamentacao=formulario.cleaned_data["fundamentacao"],
                        evidencia_ids=selecoes["evidencia"],
                        documento_ids=selecoes["documento"],
                        consulta_ids=selecoes["consulta"],
                        manifestacao_ids=selecoes["manifestacao"],
                    )
                return _feito(caso, "decisao")
            dados_da_previa = request.POST.copy()
            dados_da_previa["revisao_do_caso"] = atual.revisao_do_caso
            dados_da_previa["assinatura"] = atual.assinatura
            dados_da_previa["versao_id"] = atual.versao_id
            formulario = DecisaoForm(dados_da_previa, identidades=identidades)
            return render(
                request,
                "interface/coincidencias/detalhe.html",
                _contexto(
                    caso,
                    ator,
                    decisao_form=formulario,
                    previa=atual,
                    selecoes=selecoes,
                ),
            )
        return render(
            request,
            "interface/coincidencias/detalhe.html",
            _contexto(caso, ator, decisao_form=formulario, selecoes=selecoes),
            status=422,
        )
    raise DomainError("invalid_action", "Escolha uma ação válida.", 422)


def _selecoes_do_post(request):
    return {
        chave: request.POST.getlist(chave)
        for chave in ("evidencia", "documento", "consulta", "manifestacao")
    }


def _identidades(caso):
    por_sujeito = {}
    inscricoes = sorted(
        caso.inscricoes_do_universo,
        key=lambda item: (item.submitted_at, item.protocolo, str(item.id)),
    )
    for item in inscricoes:
        por_sujeito.setdefault(item.identity_subject, item)
    return tuple(por_sujeito.values())


def _feito(caso, acao):
    return redirect(
        reverse(
            "interface:coincidencias-detalhe",
            args=[caso.edital.processo_id, caso.edital_id, caso.id],
        )
        + f"?feito={acao}"
    )


@require_http_methods(["GET"])
def arquivo(request, processo_id, edital_id, caso_id, origem, arquivo_id):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    return entregar_a_comissao(
        request,
        ator=ator,
        processo_id=processo_id,
        edital_id=edital_id,
        caso_id=caso_id,
        origem=origem,
        arquivo_id=arquivo_id,
    )
