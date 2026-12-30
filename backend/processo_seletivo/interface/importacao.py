"""As telas da importação do Edital por arquivo (183).

**A view não decide nada que o comando decida.** Ela lê o arquivo e as decisões, chama
`conferir_importacao` ou `importar_configuracao` e escolhe a tela. Leitura, tradução, domínio,
permissão, escopo, estado, revisão e rascunho vazio são do comando, que os confere de novo na
confirmação (FR-8539).

**O vínculo da confirmação é uma assinatura** (D-005, T-002). A conferência devolve à página o
conteúdo em base64 — e não em texto: a codificação do formulário troca quebra de linha por CRLF, e
o resumo mudaria —, as decisões e um vínculo assinado sobre o resumo do conteúdo, o resumo das
decisões, o Edital, a revisão, a pessoa e o escopo. Nada fica guardado entre os dois passos.

**A porta é a da composição.** Sem identidade, a identificação; fora do escopo, sem
`edital:elaborar`, fora da elaboração, Processo que não aceita mudança ou rascunho que não está
vazio, o mesmo 404 da tela de reaproveitar (FR-8501). A confirmação é a exceção: rascunho que deixou
de estar vazio **depois** da conferência é conflito explicado, e não 404 — a pessoa acabou de ver
a tela.
"""

import base64
import binascii
import hashlib

from django.conf import settings
from django.core import signing
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.editais.application.importacao import (
    DOMINIO,
    conferir_importacao,
    importar_configuracao,
    marcar_conferido,
    preparar,
)
from processo_seletivo.editais.application.reaproveitamento import rascunho_vazio
from processo_seletivo.editais.exportacao import megabytes
from processo_seletivo.editais.importacao import CONTRATO, pacote
from processo_seletivo.editais.importacao.leitura import Recusa
from processo_seletivo.editais.importacao.traducao import resumo_das_decisoes
from processo_seletivo.interface import edital_exportado, identidade
from processo_seletivo.processos.application.selectors import obter_edital
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

SAL = "editais.importacao.v1"
TIPOS_DE_DECISAO = (
    "hora",
    "omitir",
    "reserva",
    "eliminatoria",
    "classificatoria",
    "forma",
    "fundamento",
)
CAMADA_LEGIVEL = {
    "leitura": "O arquivo não segue o formato",
    "traducao": "O arquivo traz informação que não dá para importar como está",
    "dominio": "O GPS recusa a configuração",
}
PRONTO, DECISOES, RECUSADO = "pronto", "decisoes", "recusado"
CAMPO_LEGIVEL = {
    "hora_inicio": "hora do início",
    "hora_fim": "hora do término",
    "omitir": "importar",
    "reserva": "cadastro de reserva",
    "eliminatoria": "eliminatória",
    "classificatoria": "classificatória",
    "forma": "forma",
    "fundamento": "data do fundamento",
}
VALOR_LEGIVEL = {
    "sim": "sim",
    "nao": "não",
    "nenhum": "não há",
    "limitado": "limitado",
    "ilimitado": "ilimitado",
    "pontuada": "com pontuação",
    "decisoria": "com decisão, sem nota",
}


def decisoes_legiveis(decisoes):
    """As decisões registradas, em palavras — para a conferência e para o painel."""
    legiveis = []
    for decisao in decisoes or []:
        valor = decisao.get("valor", "")
        if decisao.get("campo") == "omitir":
            valor = "não"
        legiveis.append(
            {
                **decisao,
                "campo_legivel": CAMPO_LEGIVEL.get(decisao.get("campo"), decisao.get("campo")),
                "valor_legivel": VALOR_LEGIVEL.get(valor, valor),
            }
        )
    return legiveis


def processo_aceita_mudancas(edital) -> bool:
    """A mesma pergunta do porteiro, para o cartão não oferecer o que a rota recusaria."""
    try:
        ensure_processo_accepts_changes(edital.processo)
    except DomainError:
        return False
    return True


def _porteiro(request, edital_id, *, exige_vazio=True):
    """`(ator, edital)` ou 404, pela mesma pergunta que a composição faz (FR-8500, FR-8501)."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    if not ator.can("edital:elaborar") or edital.status != Edital.Status.EM_ELABORACAO:
        raise Http404
    try:
        ensure_processo_accepts_changes(edital.processo)
    except DomainError as exc:
        raise Http404 from exc
    if exige_vazio and not rascunho_vazio(edital):
        raise Http404
    return ator, edital


def _composicao(edital, etapa="identificacao"):
    return reverse("interface:compor-etapa", args=[edital.id, etapa])


def _conteudo(request):
    """`(bytes, nome)` do arquivo enviado ou do conteúdo que a conferência devolveu."""
    arquivo = request.FILES.get("arquivo")
    if arquivo is not None:
        # O tamanho antes de ler: um arquivo de 50 MB não chega à memória para ser recusado.
        if arquivo.size > settings.EDITAL_IMPORTACAO_LIMITE_BYTES:
            raise Recusa("leitura", [_problema_de_tamanho()])
        return arquivo.read(), arquivo.name or "arquivo.json"
    codificado = request.POST.get("conteudo", "")
    if not codificado:
        return None, ""
    try:
        return base64.b64decode(codificado, validate=True), request.POST.get("nome_do_arquivo", "")
    except (binascii.Error, ValueError):
        return None, ""


def _problema_de_tamanho():
    from processo_seletivo.editais.importacao.leitura import Problema, _mib

    return Problema(
        f"O arquivo passa de {_mib(settings.EDITAL_IMPORTACAO_LIMITE_BYTES)}. Confira se é o "
        "arquivo de configuração, e não o PDF do edital."
    )


def _decisoes(post) -> dict:
    return {
        chave: valor.strip()
        for chave, valor in post.items()
        if chave.split(":", 1)[0] in TIPOS_DE_DECISAO and valor and valor.strip()
    }


def _aplicar_atalhos(post, decisoes, pedidas):
    """O atalho preenche só o que está sem resposta (FR-8530): nunca sobrescreve."""
    hora_inicio = (post.get("atalho_hora_inicio") or "").strip()
    hora_fim = (post.get("atalho_hora_fim") or "").strip()
    reserva = (post.get("atalho_reserva") or "").strip()
    for pedida in pedidas:
        if pedida.chave in decisoes or decisoes.get(f"omitir:{pedida.ref}") == "sim":
            continue
        if pedida.tipo == "hora" and pedida.chave.endswith(":inicio") and hora_inicio:
            decisoes[pedida.chave] = hora_inicio
        elif pedida.tipo == "hora" and pedida.chave.endswith(":fim") and hora_fim:
            decisoes[pedida.chave] = hora_fim
        elif pedida.tipo == "reserva" and reserva:
            decisoes[pedida.chave] = reserva
    return decisoes


def _vinculo(edital, ator, sha, decisoes):
    return signing.dumps(
        {
            "sha": sha,
            "dec": resumo_das_decisoes(decisoes),
            "edital": str(edital.pk),
            "rev": edital.revision,
            "ator": ator.subject,
            "escopo": ator.institution_scope,
            "contrato": CONTRATO,
        },
        salt=SAL,
    )


def _grupos_de_decisoes(pedidas):
    """As decisões por tipo, com a hora agrupada por Evento (UX-1053)."""
    horas, reservas, etapas, fundamentos = {}, [], {}, []
    for pedida in pedidas:
        if pedida.tipo in ("hora", "omitir"):
            evento = horas.setdefault(
                pedida.ref,
                {
                    "ref": pedida.ref,
                    "rotulo": pedida.rotulo,
                    "origem": pedida.origem,
                    "inicio": None,
                    "fim": None,
                    "omitir": None,
                },
            )
            if pedida.tipo == "omitir":
                evento["omitir"] = pedida
            else:
                evento["inicio" if pedida.chave.endswith(":inicio") else "fim"] = pedida
        elif pedida.tipo == "reserva":
            reservas.append(pedida)
        elif pedida.tipo == "fundamento":
            fundamentos.append(pedida)
        else:
            etapa = etapas.setdefault(
                pedida.ref,
                {"ref": pedida.ref, "rotulo": pedida.rotulo, "origem": pedida.origem, "itens": []},
            )
            etapa["itens"].append(pedida)
    return {
        # O Evento que a pessoa decidiu não importar fica, com a caixa marcada: ele não tem mais
        # pergunta de hora, e sem ele o formulário deixava de reenviar a omissão — a decisão se
        # desfazia na aplicação seguinte, sem aviso (revisão do PR 593).
        "horas": [e for e in horas.values() if e["inicio"] or e["fim"] or e["omitir"]],
        "reservas": reservas,
        "etapas": list(etapas.values()),
        "fundamentos": fundamentos,
    }


def _pendencias_do_gps(edital, ator):
    from processo_seletivo.interface.views import _pendencias

    return _pendencias(edital, ator=ator)


def _resumo_do_gps(pendencias):
    por_etapa = {}
    for item in pendencias:
        grupo = por_etapa.setdefault(
            item["rotulo_etapa"] or "Outras",
            {"etapa": item["rotulo_etapa"] or "Outras", "itens": []},
        )
        grupo["itens"].append(item)
    return {
        "impede": sum(1 for p in pendencias if p["severidade"] == "erro"),
        "total": len(pendencias),
        "por_etapa": list(por_etapa.values()),
    }


def _datas_do_arquivo(traducao):
    """Da primeira à última data que entra, e se as inscrições já acabaram (244, FR-14603)."""
    eventos = traducao.payload["schedule"]
    if not eventos:
        return None
    instantes = [i for evento in eventos for i in (evento["startAt"], evento["endAt"]) if i]
    inscricoes = next((e for e in eventos if e["isRegistrationPeriod"]), None)
    termino = inscricoes and inscricoes["endAt"]
    return {
        "primeira": min(instantes),
        "ultima": max(instantes),
        "encerradas": bool(termino and termino < timezone.now()),
    }


def _tela_da_conferencia(request, ator, edital, conteudo, nome, decisoes, *, aviso=""):
    conferencia = conferir_importacao(
        actor=ator,
        edital_id=edital.pk,
        expected_revision=edital.revision,
        conteudo=conteudo,
        decisoes=decisoes,
        nome_do_arquivo=nome,
        depois=lambda e: _pendencias_do_gps(e, ator),
    )
    preparo, recusa = conferencia.preparo, conferencia.recusa
    traducao = preparo.traducao if preparo else None
    if recusa is not None:
        situacao = RECUSADO
    elif traducao.pendentes:
        situacao = DECISOES
    else:
        situacao = PRONTO
    sha = hashlib.sha256(conteudo).hexdigest()
    contexto = {
        "edital": edital,
        "situacao": situacao,
        "aviso": aviso,
        "recusa": recusa,
        "camada_legivel": CAMADA_LEGIVEL.get(recusa.camada, "") if recusa else "",
        "preparo": preparo,
        "traducao": traducao,
        "documento": preparo.documento if preparo else None,
        "nome_do_arquivo": nome,
        "conteudo": base64.b64encode(conteudo).decode("ascii"),
        "decisoes": decisoes,
        "grupos": _grupos_de_decisoes(traducao.pedidas) if traducao else None,
        "decisoes_tomadas": decisoes_legiveis(traducao.decisoes) if traducao else [],
        "pendentes": len(traducao.pendentes) if traducao else 0,
        "gps": _resumo_do_gps(conferencia.pendencias_do_gps),
        "vinculo": _vinculo(edital, ator, sha, decisoes) if situacao == PRONTO else "",
        "datas_do_arquivo": _datas_do_arquivo(traducao) if situacao == PRONTO else None,
        "reprogramar": request.POST.get("datas") == "reprogramar",
        "editar_decisoes": request.POST.get("editar") == "1",
        "voltar": _composicao(edital),
        "contrato": CONTRATO,
        "status": 422 if recusa is not None and recusa.camada != DOMINIO else 200,
    }
    resposta = render(
        request, "interface/importar_conferencia.html", contexto, status=contexto["status"]
    )
    return marcar_como_privada(resposta)


@require_http_methods(["GET", "POST"])
def importar(request, edital_id):
    """Escolher o arquivo (GET) e conferir (POST) — UX-1051, UX-1052."""
    ator, edital = _porteiro(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    erros = []
    if request.method == "POST" and edital_exportado.e_do_gps(request.FILES.get("arquivo")):
        # O Edital exportado de outra instalação (253, FR-15720): o tipo se reconhece pelo
        # conteúdo, e a conferência é a dele. O arquivo de configuração segue como sempre.
        return edital_exportado.conferir(request, ator, edital)
    if request.method == "POST":
        try:
            conteudo, nome = _conteudo(request)
        except Recusa as recusa:
            erros = [{"mensagem": recusa.problemas[0].mensagem, "ancora": "arquivo"}]
        else:
            if conteudo is None:
                erros = [{"mensagem": "Escolha o arquivo de configuração.", "ancora": "arquivo"}]
            else:
                decisoes = _decisoes(request.POST)
                try:
                    preliminar = preparar(
                        conteudo, edital=edital, decisoes=decisoes, provisorio=True
                    )
                    decisoes = _aplicar_atalhos(request.POST, decisoes, preliminar.traducao.pedidas)
                except Recusa:
                    pass
                return _tela_da_conferencia(request, ator, edital, conteudo, nome, decisoes)
    resposta = render(
        request,
        "interface/importar.html",
        {
            "edital": edital,
            "erros": erros,
            "voltar": _composicao(edital),
            "limite": settings.EDITAL_IMPORTACAO_LIMITE_BYTES // (1024 * 1024),
            "limite_do_exportado": megabytes(settings.EDITAL_EXPORTADO_LIMITE_BYTES),
        },
        status=422 if erros else 200,
    )
    return marcar_como_privada(resposta)


@require_http_methods(["POST"])
def importar_confirmar(request, edital_id):
    """Gravar o que foi conferido, e só o que foi conferido (FR-8538 a FR-8540)."""
    ator, edital = _porteiro(request, edital_id, exige_vazio=False)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        conteudo, nome = _conteudo(request)
    except Recusa:
        # A confirmação não leva arquivo: um arquivo aqui não veio da conferência.
        return redirect("interface:importar", edital.id)
    decisoes = _decisoes(request.POST)
    vinculo = request.POST.get("vinculo", "")
    if conteudo is None:
        return redirect("interface:importar", edital.id)
    try:
        dados = signing.loads(vinculo, salt=SAL, max_age=settings.EDITAL_IMPORTACAO_VALIDADE_S)
    except signing.SignatureExpired:
        return _obsoleta(request, ator, edital, conteudo, nome, decisoes, expirou=True)
    except signing.BadSignature:
        return _divergente(request, ator, edital, conteudo, nome, decisoes)
    esperado = {
        "sha": hashlib.sha256(conteudo).hexdigest(),
        "dec": resumo_das_decisoes(decisoes),
        "edital": str(edital.pk),
        "ator": ator.subject,
        "escopo": ator.institution_scope,
        "contrato": CONTRATO,
    }
    if any(dados.get(chave) != valor for chave, valor in esperado.items()):
        return _divergente(request, ator, edital, conteudo, nome, decisoes)
    # A revisão é conferida **pelo comando**, depois da reserva da chave: o segundo clique do mesmo
    # vínculo encontra a importação já feita e termina onde o primeiro terminou, em vez de cair em
    # "o rascunho mudou" (o padrão do reaproveitamento, FR-017a da `023`).
    try:
        importar_configuracao(
            actor=ator,
            edital_id=edital.pk,
            expected_revision=dados["rev"],
            conteudo=conteudo,
            decisoes=decisoes,
            nome_do_arquivo=nome,
            # Uma chave por vínculo: o clique duplo cai na mesma importação.
            idempotency_key=hashlib.sha256(vinculo.encode()).hexdigest()[:64],
            correlation_id=request.correlation_id,
        )
    except Recusa:
        return _reconferir(request, ator, edital, conteudo, nome, decisoes)
    except DomainError as exc:
        if exc.code == "stale_revision":
            return _obsoleta(request, ator, edital, conteudo, nome, decisoes)
        if exc.code == "draft_not_empty":
            return _conflito(request, edital)
        raise Http404 from exc
    if request.POST.get("datas") == "reprogramar":
        return redirect("interface:reprogramar-cronograma", edital.id)
    return redirect(f"{_composicao(edital)}?salvo=importacao")


def _reconferir(request, ator, edital, conteudo, nome, decisoes, *, aviso=""):
    """Conferir de novo — salvo se o rascunho deixou de estar vazio: aí é conflito explicado.

    Sem esta pergunta, a conferência sobre um rascunho preenchido caía na recusa genérica do
    domínio (`draft_not_empty`), sem a saída que a tela de conflito oferece (revisão do PR 593).
    """
    edital.refresh_from_db()
    if not rascunho_vazio(edital):
        return _conflito(request, edital)
    return _tela_da_conferencia(request, ator, edital, conteudo, nome, decisoes, aviso=aviso)


def _obsoleta(request, ator, edital, conteudo, nome, decisoes, *, expirou=False):
    aviso = (
        "A conferência expirou. Conferimos o arquivo de novo: veja se está tudo como esperava."
        if expirou
        else "O rascunho mudou desde a conferência. Conferimos o arquivo de novo: veja se está "
        "tudo como esperava."
    )
    return _reconferir(request, ator, edital, conteudo, nome, decisoes, aviso=aviso)


def _divergente(request, ator, edital, conteudo, nome, decisoes):
    aviso = (
        "O que chegou para importar não é o que foi conferido. Conferimos de novo o que chegou: "
        "veja se está tudo como esperava."
    )
    return _reconferir(request, ator, edital, conteudo, nome, decisoes, aviso=aviso)


def _conflito(request, edital):
    resposta = render(
        request,
        "interface/importar_conflito.html",
        {"edital": edital, "voltar": _composicao(edital)},
        status=409,
    )
    return marcar_como_privada(resposta)


@require_http_methods(["POST"])
def importacao_conferir_item(request, edital_id):
    """Marcar um item da importação como conferido (FR-8550), e voltar para a etapa."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    from processo_seletivo.interface.views import CHAVES_ETAPA

    volta = request.POST.get("volta", "")
    etapa = volta if volta in CHAVES_ETAPA else CHAVES_ETAPA[0]
    try:
        marcar_conferido(
            actor=ator,
            edital_id=edital_id,
            item=request.POST.get("item", ""),
            correlation_id=request.correlation_id,
        )
    except DomainError as exc:
        raise Http404 from exc
    destino = reverse("interface:compor-etapa", args=[edital_id, etapa])
    # O grupo do item volta aberto: marcar e perder o lugar na lista seria o atrito da conferência.
    grupo = request.POST.get("item", "").split(":", 1)[0]
    grupo = grupo if grupo in ("pendencia", "nao_importado") else ""
    return redirect(f"{destino}?painel=importacao&grupo={grupo}#da-importacao")


# ---- orientação e downloads (FR-8552, FR-8555) -------------------------------------------------


@require_http_methods(["GET"])
def arquivo_de_configuracao(request):
    """A orientação, para toda identidade da gestão: não mostra dado de Edital nenhum."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    return render(
        request,
        "interface/arquivo_de_configuracao.html",
        {
            "contrato": CONTRATO,
            "versao_da_skill": pacote.VERSAO,
            "limite": settings.EDITAL_IMPORTACAO_LIMITE_BYTES // (1024 * 1024),
            "pacote": pacote.NOME_DO_PACOTE,
        },
    )


@require_http_methods(["GET"])
def arquivo_de_configuracao_baixar(request, arquivo):
    """Lista literal de arquivos, como a Documentação (D-002 da `105`): o que não está nela, 404."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    baixavel = pacote.baixaveis().get(arquivo)
    if baixavel is None:
        raise Http404
    conteudo, tipo = baixavel
    resposta = HttpResponse(conteudo, content_type=tipo)
    resposta["Content-Disposition"] = f'attachment; filename="{arquivo}"'
    return resposta
