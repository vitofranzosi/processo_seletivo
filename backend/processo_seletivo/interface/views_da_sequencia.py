"""As portas da sequência de convocação, do acréscimo do Perfil e da chamada externa (184).

**Módulo próprio, como o da `155`**, e pela mesma porta da ocupação — `_edital_para_classificar`
com a gestão da comissão, importada de `views.py`. Nenhum `Http404` nasce aqui: o marco fora do
Perfil e o identificador malformado são as negativas que as funções de `views.py` já classificam no
inventário da `033`.

**Dois passos na mesma rota**, como o acréscimo da `097`: sem `confirmar`, a conferência; com ele,
o ato. A conferência não abre sobre o que o ato recusaria — a recusa volta à ocupação, dita —, e a
leitura mudada entre a conferência e o clique volta à conferência, recalculada.

**A D-007 não tem botão** (FR-8632): havendo conflito, a conferência mostra quem e onde, e não
oferece confirmar.
"""

from datetime import date, datetime
from uuid import uuid4

from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.interface import identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

#: As recusas que se corrigem no formulário: a tela volta a ele, com o que foi digitado.
_VOLTA_AO_FORMULARIO = {
    "fundamento_obrigatorio",
    "motivo_obrigatorio",
    "regra_de_fim_obrigatoria",
    "posicao_fora_do_quadro",
    "sequencia_vazia",
    "reversao_invalida",
}
_REFAZ_A_CONFERENCIA = {"leitura_do_recorte_mudou", *_VOLTA_AO_FORMULARIO}


def _porta(request, edital_id, marco_id):
    from processo_seletivo.interface import views

    ator, edital, _ = views._edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return None, None, None, identidade.pedir_identificacao(request)
    perfil_id = views._perfil_do_marco(edital, marco_id)
    return ator, edital, perfil_id, None


def _destino(edital_id, marco_id):
    # Sem `#sequencia`: a âncora rolava a página para o bloco e deixava acima dele, fora da
    # vista, a mensagem que diz o que o ato fez — ou por que foi recusado. O bloco é o primeiro
    # da ocupação, e cabe na tela junto com ela.
    return reverse("interface:ocupacao", args=[edital_id, marco_id])


def _recusa(request, edital_id, marco_id, erro, acao):
    from processo_seletivo.interface import views

    return views._recusa_da_ocupacao(request, _destino(edital_id, marco_id), erro, acao)


def _data(valor):
    try:
        return date.fromisoformat((valor or "").strip()) if (valor or "").strip() else None
    except ValueError:
        return None


def _instante(valor):
    texto = (valor or "").strip()
    if not texto:
        return None
    try:
        lido = datetime.fromisoformat(texto)
    except ValueError:
        return None
    return timezone.make_aware(lido) if timezone.is_naive(lido) else lido


def _render(request, template, contexto):
    return marcar_como_privada(render(request, template, contexto))


# --- A transcrição (US1) -------------------------------------------------------------------------


@require_http_methods(["GET", "POST"])
def sequencia(request, edital_id, marco_id):
    """O formulário da transcrição, a conferência da sequência lida, e o ato (FR-8600)."""
    from processo_seletivo.ocupacao.application import sequencia as transcricao

    ator, edital, perfil_id, resposta = _porta(request, edital_id, marco_id)
    if resposta is not None:
        return resposta
    campos = {
        "texto": request.POST.get("texto", ""),
        "regra_de_fim": (request.POST.get("regra_de_fim") or "").strip(),
        "fundamento": (request.POST.get("fundamento") or "").strip(),
        "reversao": (request.POST.get("reversao") or "").strip(),
        "convocacao_externa": request.POST.get("convocacao_externa") == "1",
        "motivo": (request.POST.get("motivo") or "").strip(),
    }
    vigente = transcricao.sequencia_vigente(edital=edital, perfil_id=perfil_id)
    if getattr(vigente, "publicada", False):
        # O bloco da ocupação não leva aqui quando a sequência é a publicada, mas o endereço
        # abria o formulário de substituir, preenchido com ela: a recusa chegava só no clique.
        return _recusa(request, edital_id, marco_id, transcricao.recusa_da_publicada(), "sequencia")
    chave = request.POST.get("chave") or uuid4().hex
    aviso = ""
    if request.method == "POST" and request.POST.get("confirmar") == "1":
        try:
            request.session["resultado_da_ocupacao"] = transcricao.transcrever_sequencia(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                perfil_id=perfil_id,
                marco_id=marco_id,
                texto=campos["texto"],
                regra_de_fim=campos["regra_de_fim"],
                fundamento=campos["fundamento"],
                convocacao_externa=campos["convocacao_externa"],
                reversao_transcrita_=campos["reversao"],
                substitui_id=vigente.id if vigente is not None else None,
                motivo=campos["motivo"],
                leitura_confirmada=request.POST.get("leitura", ""),
                idempotency_key=chave,
                correlation_id=f"interface-sequencia-{edital_id}",
            )
            request.session["acao_da_ocupacao"] = "sequencia"
            return redirect(_destino(edital_id, marco_id))
        except DomainError as erro:
            if erro.code not in _REFAZ_A_CONFERENCIA:
                return _recusa(request, edital_id, marco_id, erro, "sequencia")
            aviso = erro.detail
    previa = None
    if request.method == "POST":
        previa = transcricao.previa_da_transcricao(
            edital=edital,
            perfil_id=perfil_id,
            texto=campos["texto"],
            regra_de_fim=campos["regra_de_fim"],
        )
        # **A conferência só abre sobre o que o ato aceitaria** (a regra da `097`): a recusa de
        # campo volta ao formulário, onde o campo está, e não a uma conferência que o esconde.
        try:
            transcricao.conferir_transcricao(
                previa,
                fundamento=campos["fundamento"],
                reversao_transcrita_=campos["reversao"],
                substitui_id=vigente.id if vigente is not None else None,
                motivo=campos["motivo"],
                edital=edital,
                marco_id=marco_id,
            )
        except DomainError as erro:
            if erro.code not in _VOLTA_AO_FORMULARIO:
                return _recusa(request, edital_id, marco_id, erro, "sequencia")
            aviso = aviso or erro.detail
            previa = {**previa, "voltaAoFormulario": True}
    leitura = transcricao.leitura_da_sequencia(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id
    )
    if leitura is None:
        return _recusa(
            request,
            edital_id,
            marco_id,
            DomainError(
                "sequencia_sem_modalidade",
                "Este Perfil não reparte vagas entre modalidades, ou não publicou cadastro de "
                "reserva: a sequência de convocação não se aplica a ele.",
                409,
            ),
            "sequencia",
        )
    if not campos["texto"] and vigente is not None and request.method == "GET":
        campos["texto"] = "\n".join(
            leitura["codigoDoRecorte"].get(r, "AMPLA") for r in vigente.posicoes
        )
        campos["regra_de_fim"] = vigente.regra_de_fim
        campos["reversao"] = vigente.reversao
    return _render(
        request,
        "interface/ocupacao_sequencia.html",
        {
            "processo": edital.processo,
            "edital": edital,
            "marco_id": marco_id,
            "leitura": leitura,
            "vigente": vigente,
            "previa": previa,
            # Um nome só para «a conferência abriu»: o título dizia «Conferir a sequência de N
            # posições» também quando a tela voltava ao formulário, com o erro.
            "conferencia": bool(
                previa
                and not previa.get("erros")
                and previa.get("posicoes")
                and not previa.get("voltaAoFormulario")
            ),
            "campos": campos,
            "chave_idempotencia": chave,
            "aviso": aviso,
        },
    )


@require_http_methods(["POST"])
def historia(request, edital_id, marco_id):
    """Dar por registrada a história de fora do sistema (FR-8626), em um passo com fundamento."""
    from processo_seletivo.ocupacao.application import sequencia as transcricao

    ator, edital, perfil_id, resposta = _porta(request, edital_id, marco_id)
    if resposta is not None:
        return resposta
    try:
        request.session["resultado_da_ocupacao"] = transcricao.registrar_historia(
            actor=ator,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=perfil_id,
            fundamento=request.POST.get("fundamento", ""),
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=f"interface-historia-{edital_id}",
        )
        request.session["acao_da_ocupacao"] = "historia"
    except DomainError as erro:
        return _recusa(request, edital_id, marco_id, erro, "historia")
    return redirect(_destino(edital_id, marco_id))


# --- O acréscimo do Perfil (US2) e o desfazimento do lote (US4) ---------------------------------


@require_http_methods(["POST"])
def acrescimo_no_perfil(request, edital_id, marco_id):
    """A conferência vaga a vaga e o ato do acréscimo do Perfil (FR-8607, FR-8616)."""
    from processo_seletivo.convocacao.application.selectors import chamadas_do_perfil
    from processo_seletivo.ocupacao.application import acrescimo as acrescimo_da_097
    from processo_seletivo.ocupacao.application import acrescimo_do_perfil as perfil

    ator, edital, perfil_id, resposta = _porta(request, edital_id, marco_id)
    if resposta is not None:
        return resposta
    campos = {
        "quantidade": (request.POST.get("quantidade") or "").strip(),
        "origem": (request.POST.get("origem") or "").strip(),
        "fundamento": (request.POST.get("fundamento") or "").strip(),
        "referencia": (request.POST.get("referencia") or "").strip(),
        "fato_em": (request.POST.get("fato_em") or "").strip(),
    }
    fato_em = _data(campos["fato_em"])
    chave = request.POST.get("chave") or uuid4().hex
    aviso = ""
    if request.POST.get("confirmar") == "1":
        try:
            request.session["resultado_da_ocupacao"] = perfil.acrescentar_vagas_no_perfil(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                perfil_id=perfil_id,
                marco_id=marco_id,
                quantidade=campos["quantidade"],
                origem=campos["origem"],
                fundamento=campos["fundamento"],
                referencia=campos["referencia"],
                fato_em=fato_em,
                chamadas_do_perfil=chamadas_do_perfil,
                leitura_confirmada=request.POST.get("leitura", ""),
                idempotency_key=chave,
                correlation_id=f"interface-acrescimo-no-perfil-{edital_id}",
            )
            request.session["acao_da_ocupacao"] = "acrescimo_no_perfil"
            return redirect(_destino(edital_id, marco_id))
        except DomainError as erro:
            if erro.code != "leitura_do_recorte_mudou":
                return _recusa(request, edital_id, marco_id, erro, "acrescimo")
            aviso = erro.detail
    try:
        acrescimo_da_097.conferir_campos(
            quantidade=campos["quantidade"],
            origem=campos["origem"],
            fundamento=campos["fundamento"],
        )
        previa = perfil.previa_do_acrescimo_no_perfil(
            edital=edital,
            perfil_id=perfil_id,
            marco_id=marco_id,
            quantidade=campos["quantidade"],
            chamadas_do_perfil=chamadas_do_perfil,
            fato_em=fato_em,
        )
        if previa["recusa"] is not None and not previa["conflitos"]:
            perfil.conferir_previa(previa)
    except DomainError as erro:
        return _recusa(request, edital_id, marco_id, erro, "acrescimo")
    return _render(
        request,
        "interface/ocupacao_acrescimo_no_perfil.html",
        {
            "processo": edital.processo,
            "edital": edital,
            "marco_id": marco_id,
            "modo": "acrescimo",
            "previa": previa,
            "campos": campos,
            "quantidade": int(campos["quantidade"]),
            "chave_idempotencia": chave,
            "aviso": aviso,
        },
    )


@require_http_methods(["POST"])
def desfazer_lote(request, edital_id, marco_id):
    """A conferência e o ato do desfazimento do lote, que devolve as posições (FR-8619)."""
    from processo_seletivo.convocacao.application.selectors import (
        chamadas_do_perfil,
        pessoas_chamadas,
    )
    from processo_seletivo.ocupacao.application import acrescimo as acrescimo_da_097
    from processo_seletivo.ocupacao.application import acrescimo_do_perfil as perfil

    ator, edital, _, resposta = _porta(request, edital_id, marco_id)
    if resposta is not None:
        return resposta
    lote = (request.POST.get("lote") or "").strip()
    campos = {
        "quantidade": (request.POST.get("quantidade") or "").strip(),
        "motivo": (request.POST.get("motivo") or "").strip(),
    }
    chave = request.POST.get("chave") or uuid4().hex
    aviso = ""
    if request.POST.get("confirmar") == "1":
        try:
            request.session["resultado_da_ocupacao"] = perfil.desfazer_lote(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                lote=lote,
                quantidade=campos["quantidade"],
                motivo=campos["motivo"],
                pessoas_chamadas=pessoas_chamadas,
                chamadas_do_perfil=chamadas_do_perfil,
                leitura_confirmada=request.POST.get("leitura", ""),
                idempotency_key=chave,
                correlation_id=f"interface-desfazer-lote-{edital_id}",
            )
            request.session["acao_da_ocupacao"] = "desfazimento_do_lote"
            return redirect(_destino(edital_id, marco_id))
        except DomainError as erro:
            if erro.code not in ("leitura_do_recorte_mudou", "motivo_obrigatorio"):
                return _recusa(request, edital_id, marco_id, erro, "desfazimento")
            aviso = erro.detail
    try:
        # A quantidade antes da prévia: com conflito da D-007, a conferência abre sem passar por
        # `conferir_desfazimento`, e a tela converteria em número o que não é número.
        acrescimo_da_097._quantidade_do_ato(campos["quantidade"])
        previa = perfil.previa_do_desfazimento_do_lote(
            edital=edital,
            lote=lote,
            quantidade=campos["quantidade"],
            pessoas_chamadas=pessoas_chamadas,
            chamadas_do_perfil=chamadas_do_perfil,
        )
        if previa["recusa"] is not None and not previa["conflitos"]:
            perfil.conferir_desfazimento(previa)
    except DomainError as erro:
        return _recusa(request, edital_id, marco_id, erro, "desfazimento")
    return _render(
        request,
        "interface/ocupacao_acrescimo_no_perfil.html",
        {
            "processo": edital.processo,
            "edital": edital,
            "marco_id": marco_id,
            "modo": "desfazimento",
            "previa": previa,
            "campos": campos,
            "lote": lote,
            "quantidade": int(campos["quantidade"]),
            "chave_idempotencia": chave,
            "aviso": aviso,
        },
    )


# --- A chamada externa (US5) ---------------------------------------------------------------------


@require_http_methods(["GET", "POST"])
def chamada_externa(request, edital_id, marco_id):
    """O formulário, a conferência e o ato da chamada feita fora do sistema (FR-8624)."""
    from processo_seletivo.convocacao.application import externa
    from processo_seletivo.convocacao.application import selectors as convocacao_selectors
    from processo_seletivo.editais.domain.recortes import recortes_do_perfil
    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.interface import views
    from processo_seletivo.ocupacao.application import efeitos
    from processo_seletivo.ocupacao.application import selectors as ocupacao
    from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
    from processo_seletivo.publicacoes.application.selectors import effective_version

    ator, edital, perfil_id, resposta = _porta(request, edital_id, marco_id)
    if resposta is not None:
        return resposta
    recortes = recortes_do_perfil(
        effective_version(edital_id=edital.id).content, perfil_id=perfil_id
    )
    lista = (request.POST.get("lista") or request.GET.get("lista") or "").strip()
    lista_id = views._identidade_ou_404(lista) if lista else None
    progrediram, _, _ = ocupacao.progrediram_em_ordem(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    nomes = dict(Inscricao.objects.filter(id__in=progrediram).values_list("id", "nome"))
    # **Quem já tem chamada no Perfil sai da escolha** — pendente ou atendida, em qualquer
    # recorte: é o mesmo `chamadas_do_perfil` com que o ato recusa a duplicata, e a recusa
    # continua lá. A posição mostrada é a da ordem, e não a da lista filtrada.
    ja_chamadas = convocacao_selectors.chamadas_do_perfil(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id
    )
    # E quem desistiu do curso inteiro (208, FR-11205): não tem chamada em aberto, e o comando o
    # recusa em toda lista.
    desistentes = {
        chave_da_inscricao(i)
        for i in efeitos.exclusoes_do_perfil(
            efeitos.efeitos_do_recorte(
                edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
            )
        )
    }
    pessoas = [
        {"id": str(i), "nome": nomes.get(i) or nomes.get(str(i)) or "", "posicao": n}
        for n, i in enumerate(progrediram, start=1)
        if chave_da_inscricao(i) not in ja_chamadas and chave_da_inscricao(i) not in desistentes
    ]
    campos = {
        "lista": lista,
        "inscricao": (request.POST.get("inscricao") or "").strip(),
        "fundamento": (request.POST.get("fundamento") or "").strip(),
        "ato_em": (request.POST.get("ato_em") or "").strip(),
        "documento": (request.POST.get("documento") or "").strip(),
        "vencimento": (request.POST.get("vencimento") or "").strip(),
    }
    chave = request.POST.get("chave") or uuid4().hex
    aviso, codigo = "", ""
    conferencia = False
    if request.method == "POST":
        try:
            # **Data malformada não é data ausente**: a conferência só sabe que não recebeu
            # instante, e diria "diga em que data", o que confunde quem digitou uma.
            for campo, rotulo in (("ato_em", "do ato"), ("vencimento", "do vencimento")):
                if campos[campo] and _instante(campos[campo]) is None:
                    raise DomainError(
                        "data_invalida",
                        f"A data {rotulo} não foi entendida: use dia, mês, ano, hora e minuto.",
                        422,
                        campo=campo,
                    )
            if not campos["inscricao"]:
                raise DomainError(
                    "inscricao_obrigatoria", "Escolha quem foi chamado.", 422, campo="inscricao"
                )
            externa.conferir_campos(
                ato_em=_instante(campos["ato_em"]),
                documento=campos["documento"],
                vencimento=_instante(campos["vencimento"]),
                edital=edital,
            )
            conferencia = True
        except DomainError as erro:
            aviso, codigo = erro.detail, erro.code
    if conferencia and request.POST.get("confirmar") == "1":
        try:
            request.session["resultado_da_ocupacao"] = externa.registrar_chamada_externa(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                perfil_id=perfil_id,
                marco_id=marco_id,
                lista_id=lista_id,
                inscricao_id=campos["inscricao"],
                fundamento=campos["fundamento"],
                ato_em=_instante(campos["ato_em"]),
                documento=campos["documento"],
                vencimento=_instante(campos["vencimento"]),
                idempotency_key=chave,
                correlation_id=f"interface-chamada-externa-{edital_id}",
            )
            request.session["acao_da_ocupacao"] = "chamada_externa"
            return redirect(_destino(edital_id, marco_id))
        except DomainError as erro:
            aviso, codigo = erro.detail, erro.code
            conferencia = False
    escolhida = next((p for p in pessoas if p["id"] == campos["inscricao"]), None)
    return _render(
        request,
        "interface/ocupacao_chamada_externa.html",
        {
            "processo": edital.processo,
            "edital": edital,
            "marco_id": marco_id,
            "recortes": [{"id": str(r) if r else "", "rotulo": rotulo} for r, rotulo in recortes],
            "pessoas": pessoas,
            "escolhida": escolhida,
            "campos": campos,
            "conferencia": conferencia and escolhida is not None,
            # As datas da conferência como quem confere as lê: o `datetime-local` chegava cru,
            # «2026-12-10T16:22», ao lado da frase que pede para conferi-las.
            "ato_em": _instante(campos["ato_em"]),
            "vencimento": _instante(campos["vencimento"]),
            # A recusa por validade leva ao lugar que resolve (187, UX-1103).
            "caminho_da_validade": (
                reverse("interface:validade-do-processo-seletivo", args=[edital.id])
                if codigo in ("validade_expirada", "inicio_da_validade_nao_registrado")
                else ""
            ),
            "chave_idempotencia": chave,
            "aviso": aviso,
        },
    )
