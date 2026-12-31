"""As telas da biblioteca de Modelos de Edital: biblioteca, detalhe, aplicar e curadoria (188).

Desde a `201`, a biblioteca tem duas seções — os modelos da instituição e os do GPS — e os modelos
do GPS têm detalhe e aplicação próprios, pela chave textual, com a data das inscrições (a âncora) no
endereço do detalhe e no formulário de aplicar. O curador não tem ação nenhuma sobre eles.

**A view não decide nada que o comando decida.** Permissão, escopo, situação do Edital, rascunho
vazio, elegibilidade do modelo e revisão são do serviço (`editais/application/modelos.py`), que os
confere de novo em cada ato; as recusas dele chegam à moldura da área pelo
`RecusaDoDominioMiddleware`, como em toda a gestão.

**O destino viaja no endereço.** Vindo da composição, a biblioteca e o detalhe levam `edital=<id>`,
e é ele que faz o detalhe mostrar a aplicabilidade e a ação de usar (FR-9021). O destino é conferido
como a tela de reaproveitar o confere: fora do escopo, sem `edital:elaborar` ou fora da elaboração,
o mesmo 404 — oferecer o que o comando recusaria é pior do que não oferecer.
"""

from datetime import date
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.http import require_http_methods

from processo_seletivo.editais.application import modelos as servico
from processo_seletivo.editais.application import modelos_de_referencia as referencia
from processo_seletivo.editais.application.reaproveitamento import (
    o_que_sera_descartado,
    rascunho_vazio,
)
from processo_seletivo.editais.domain.modelos import titulo_sem_o_numero
from processo_seletivo.editais.domain.referencia import ancora_aceitavel
from processo_seletivo.editais.models.modelos import (
    FINALIDADE_MAXIMA,
    NOME_MAXIMO,
    ModeloDeEdital,
)
from processo_seletivo.interface import identidade
from processo_seletivo.interface.navegacao import declarar_secao
from processo_seletivo.processos.application.selectors import obter_edital
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError

ROTA_DA_SECAO = "interface:modelos-de-edital"

# A mensagem de cada ato da curadoria, no topo da página para onde ele leva (UX-1129).
SALVOS = {
    "disponibilizado": "Modelo disponibilizado. Ele já aparece na biblioteca de todas as unidades.",
    "editado": "Modelo salvo.",
    "versao": "A versão-base foi atualizada. Os Editais já criados com o modelo não mudam.",
    "descontinuado": "Modelo descontinuado. Ele saiu da biblioteca; os Editais já criados com ele "
    "não mudam.",
    "reativado": "Modelo reativado. Ele voltou à biblioteca.",
}


def _ator(request):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None
    declarar_secao(request, ROTA_DA_SECAO)
    return ator


def _destino(ator, identificador):
    """O Edital vazio de onde a pessoa veio, ou `None` quando ela não veio de nenhum."""
    if not identificador:
        return None
    try:
        edital = obter_edital(actor=ator, edital_id=identificador)
    except (ValidationError, ValueError, TypeError) as exc:
        # O identificador chega de endereço ou de formulário, e `UUIDField` levanta
        # `ValidationError` para texto que não é UUID: sem isto, 500 em vez do 404 indistinguível.
        raise Http404 from exc
    if (
        edital is None
        or not ator.no(edital.processo_id).can(servico.ELABORAR)
        or edital.status != Edital.Status.EM_ELABORACAO
    ):
        raise Http404
    return edital


def _com_destino(rota, args, destino):
    endereco = reverse(rota, args=args)
    return f"{endereco}?{urlencode({'edital': destino.id})}" if destino is not None else endereco


def _composicao(edital):
    return reverse("interface:compor-etapa", args=[edital.id, "identificacao"])


@require_http_methods(["GET"])
def biblioteca(request):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    servico.exigir_leitura(ator)
    destino = _destino(ator, request.GET.get("edital"))
    busca = (request.GET.get("busca") or "").strip()
    categoria = request.GET.get("categoria") or ""
    if categoria not in ModeloDeEdital.Categoria.values:
        categoria = ""
    pode_curar = ator.can(servico.CURAR)
    fichas = servico.biblioteca(ator, busca=busca, categoria=categoria)
    # **Duas seções, a da instituição primeiro** (201, FR-10409, D-009). A busca e a categoria
    # valem para as duas (FR-10411); cada seção diz, em uma linha, que está vazia ou que nada dela
    # corresponde, sem esconder a outra.
    do_gps = referencia.biblioteca(ator, busca=busca, categoria=categoria)
    return render(
        request,
        "interface/modelos_de_edital.html",
        {
            "fichas": [
                {
                    "ficha": ficha,
                    "endereco": _com_destino(
                        "interface:modelo-de-edital", [ficha.modelo.id], destino
                    ),
                }
                for ficha in fichas
            ],
            "do_gps": [
                {
                    "ficha": ficha,
                    "endereco": _com_destino(
                        "interface:modelo-de-referencia", [ficha.modelo.chave], destino
                    ),
                }
                for ficha in do_gps
            ],
            "ha_modelo_do_gps": bool(referencia.oferecidos()),
            "fora": servico.fora_da_biblioteca(ator) if pode_curar else [],
            "categorias": [
                {
                    "valor": valor,
                    "rotulo": rotulo,
                    "atual": valor == categoria,
                    "endereco": "?"
                    + urlencode(
                        {
                            chave: item
                            for chave, item in (
                                ("edital", destino.id if destino else ""),
                                ("busca", busca),
                                ("categoria", valor),
                            )
                            if item
                        }
                    ),
                }
                for valor, rotulo in [("", "Todas"), *ModeloDeEdital.Categoria.choices]
            ],
            "busca": busca,
            "categoria": categoria,
            "filtrado": bool(busca or categoria),
            "destino": destino,
            "pode_curar": pode_curar,
            "salvo": SALVOS.get(request.GET.get("salvo", "")),
        },
    )


def _contexto_do_detalhe(request, ator, modelo, destino, *, erro=None):
    ficha = servico.ficha(modelo)
    contexto = {
        "ficha": ficha,
        "modelo": modelo,
        "destino": destino,
        "erro": erro,
        "pode_curar": ator.can(servico.CURAR),
        "salvo": SALVOS.get(request.GET.get("salvo", "")),
        "voltar": _com_destino("interface:modelos-de-edital", [], destino),
        "categorias": ModeloDeEdital.Categoria.choices,
    }
    if destino is not None and ficha.oferecido:
        destino.refresh_from_db()
        contexto["aplicabilidade"] = servico.conferir_modelo(
            actor=ator,
            edital_id=destino.id,
            modelo_id=modelo.id,
            expected_revision=destino.revision,
        )
        contexto["vazio"] = rascunho_vazio(destino)
        contexto["descarte"] = None if contexto["vazio"] else o_que_sera_descartado(destino)
        contexto["chave_idempotencia"] = f"ui-{uuid4().hex}"
    if contexto["pode_curar"]:
        vigente = servico.versao_vigente_da_base(modelo) if ficha.oferecido else None
        contexto["versao_nova"] = vigente if vigente and vigente.pk != modelo.versao_id else None
        contexto["aplicacoes"] = servico.aplicacoes_do_modelo(modelo).count()
    return contexto


@require_http_methods(["GET"])
def detalhe(request, modelo_id):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    modelo = servico.obter(ator, modelo_id)
    destino = _destino(ator, request.GET.get("edital"))
    return render(
        request,
        "interface/modelo_de_edital.html",
        _contexto_do_detalhe(request, ator, modelo, destino),
    )


@require_http_methods(["POST"])
def aplicar(request, modelo_id):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = _destino(ator, request.POST.get("edital"))
    if destino is None:
        raise Http404
    confirmada = bool(request.POST.get("confirmar_troca"))
    chave = request.POST.get("chave_idempotencia", "")
    # **A revisão que a pessoa viu**, e não a do momento do POST: é ela que faz o comando recusar
    # (412) quando alguém compôs o rascunho entre a leitura e o clique — sem isso, a substituição
    # apagaria o que a confirmação não chegou a enumerar.
    revisao = _revisao(request)
    try:
        servico.aplicar_modelo(
            actor=ator,
            edital_id=destino.id,
            modelo_id=modelo_id,
            expected_revision=revisao if revisao >= 0 else destino.revision,
            idempotency_key=chave,
            correlation_id=getattr(request, "correlation_id", ""),
            substituindo=confirmada,
        )
    except DomainError as exc:
        if exc.status in (403, 404):
            raise
        modelo = servico.obter(ator, modelo_id)
        if exc.code == "draft_not_empty" and not confirmada:
            # A recusa apresentada na forma em que se pode agir sobre ela, como no `023`: o que se
            # perde é enumerado antes de se perder.
            return render(
                request,
                "interface/modelo_de_edital_confirmar.html",
                {
                    "acao": reverse("interface:modelo-de-edital-aplicar", args=[modelo.id]),
                    "modelo": modelo,
                    "destino": destino,
                    "descarte": o_que_sera_descartado(destino),
                    "chave_idempotencia": chave,
                    "revisao": destino.revision,
                    "voltar": _com_destino("interface:modelo-de-edital", [modelo.id], destino),
                },
            )
        return render(
            request,
            "interface/modelo_de_edital.html",
            _contexto_do_detalhe(request, ator, modelo, destino, erro=exc.detail),
            status=exc.status if exc.status in (409, 412, 422) else 200,
        )
    return redirect(f"{_composicao(destino)}?salvo=modelo")


# ---- curadoria ----------------------------------------------------------------------------------


def _formulario(
    request, *, modo, valores, modelo=None, bases=None, busca="", erro=None, status=200
):
    return render(
        request,
        "interface/modelo_de_edital_formulario.html",
        {
            "modo": modo,
            "modelo": modelo,
            "valores": valores,
            "bases": bases,
            "busca": busca,
            "erro": erro,
            "categorias": ModeloDeEdital.Categoria.choices,
            "nome_maximo": NOME_MAXIMO,
            "finalidade_maxima": FINALIDADE_MAXIMA,
            "voltar": reverse("interface:modelos-de-edital"),
        },
        status=status,
    )


def _valores_do_formulario(request):
    return {
        "nome": request.POST.get("nome", ""),
        "finalidade": request.POST.get("finalidade", ""),
        "categoria": request.POST.get("categoria", ""),
        "edital": request.POST.get("edital", ""),
        "chave_idempotencia": request.POST.get("chave_idempotencia") or f"ui-{uuid4().hex}",
    }


def _bases(ator, busca):
    from processo_seletivo.unidades.models import Unidade

    siglas = {unidade.codigo: unidade.sigla for unidade in Unidade.objects.all()}
    return [
        {
            "edital": edital,
            "titulo": titulo_sem_o_numero(edital.number, edital.year, edital.title),
            "unidade": siglas.get(edital.institution_scope, edital.institution_scope),
        }
        for edital in servico.bases_elegiveis(ator, busca=busca)[:50]
    ]


@require_http_methods(["GET", "POST"])
def disponibilizar(request):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    require_permission(ator, servico.CURAR)
    if request.method == "POST":
        valores = _valores_do_formulario(request)
        try:
            servico.disponibilizar(
                actor=ator,
                edital_id=valores["edital"],
                nome=valores["nome"],
                finalidade=valores["finalidade"],
                categoria=valores["categoria"],
                idempotency_key=valores["chave_idempotencia"],
                correlation_id=getattr(request, "correlation_id", ""),
            )
        except DomainError as exc:
            if exc.status == 403:
                raise
            mensagem = (
                "Escolha um Edital publicado ou encerrado." if exc.status == 404 else exc.detail
            )
            return _formulario(
                request,
                modo="disponibilizar",
                valores=valores,
                bases=_bases(ator, ""),
                erro={"mensagem": mensagem, "campo": exc.campo or "edital"},
                status=exc.status if exc.status != 404 else 422,
            )
        return redirect(f"{reverse('interface:modelos-de-edital')}?salvo=disponibilizado")
    busca = (request.GET.get("busca") or "").strip()
    return _formulario(
        request,
        modo="disponibilizar",
        valores={
            "nome": "",
            "finalidade": "",
            "categoria": "",
            "edital": request.GET.get("edital", ""),
            "chave_idempotencia": f"ui-{uuid4().hex}",
        },
        bases=_bases(ator, busca),
        busca=busca,
    )


def _endereco_do_modelo(modelo, salvo):
    return f"{reverse('interface:modelo-de-edital', args=[modelo.id])}?salvo={salvo}"


@require_http_methods(["GET", "POST"])
def editar(request, modelo_id):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    require_permission(ator, servico.CURAR)
    modelo = servico.obter(ator, modelo_id)
    if request.method == "POST":
        valores = _valores_do_formulario(request)
        try:
            servico.editar(
                actor=ator,
                modelo_id=modelo.id,
                expected_revision=_revisao(request),
                nome=valores["nome"],
                finalidade=valores["finalidade"],
                categoria=valores["categoria"],
                correlation_id=getattr(request, "correlation_id", ""),
            )
        except DomainError as exc:
            if exc.status in (403, 404):
                raise
            return _formulario(
                request,
                modo="editar",
                valores=valores,
                modelo=modelo,
                erro={"mensagem": exc.detail, "campo": exc.campo},
                status=exc.status,
            )
        return redirect(_endereco_do_modelo(modelo, "editado"))
    return _formulario(
        request,
        modo="editar",
        modelo=modelo,
        valores={
            "nome": modelo.nome,
            "finalidade": modelo.finalidade,
            "categoria": modelo.categoria,
        },
    )


def _revisao(request):
    try:
        return int(request.POST.get("revisao", ""))
    except ValueError:
        return -1


def _ato_de_curadoria(request, modelo_id, comando, salvo):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    require_permission(ator, servico.CURAR)
    modelo = servico.obter(ator, modelo_id)
    try:
        comando(
            actor=ator,
            modelo_id=modelo.id,
            expected_revision=_revisao(request),
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as exc:
        if exc.status in (403, 404):
            raise
        return render(
            request,
            "interface/modelo_de_edital.html",
            _contexto_do_detalhe(request, ator, modelo, None, erro=exc.detail),
            status=exc.status,
        )
    return redirect(_endereco_do_modelo(modelo, salvo))


@require_http_methods(["POST"])
def atualizar_versao(request, modelo_id):
    return _ato_de_curadoria(request, modelo_id, servico.atualizar_versao, "versao")


@require_http_methods(["POST"])
def descontinuar(request, modelo_id):
    return _ato_de_curadoria(request, modelo_id, servico.descontinuar, "descontinuado")


@require_http_methods(["POST"])
def reativar(request, modelo_id):
    return _ato_de_curadoria(request, modelo_id, servico.reativar, "reativado")


# ---- os modelos do GPS (201) --------------------------------------------------------------------


def _data_da_ancora(valor):
    """A data informada, ou `None` quando não há; `ValueError` quando há e não é data."""
    valor = (valor or "").strip()
    if not valor:
        return None
    data = date.fromisoformat(valor)
    if not ancora_aceitavel(data):
        raise ValueError(valor)
    return data


def _contexto_da_referencia(
    request, ator, oferta, destino, *, ancora=None, erro=None, erro_da_ancora=None
):
    ficha = referencia.ficha(oferta, ancora=ancora)
    contexto = {
        "ficha": ficha,
        "modelo": oferta.modelo,
        "destino": destino,
        "erro": erro,
        "erro_da_ancora": erro_da_ancora,
        "ancora": ancora,
        "voltar": _com_destino("interface:modelos-de-edital", [], destino),
    }
    if destino is not None:
        destino.refresh_from_db()
        # Com a data informada, ou com a do dia (FR-10447): a pergunta é se o modelo se aplica a
        # este Edital, e o dia de hoje é o que se tem antes de a pessoa dizer outro.
        contexto["aplicabilidade"] = referencia.conferir_modelo_de_referencia(
            actor=ator,
            edital_id=destino.id,
            chave=oferta.modelo.chave,
            expected_revision=destino.revision,
            data_ancora=ancora,
        )
        contexto["vazio"] = rascunho_vazio(destino)
        contexto["descarte"] = None if contexto["vazio"] else o_que_sera_descartado(destino)
        contexto["chave_idempotencia"] = f"ui-{uuid4().hex}"
    return contexto


@require_http_methods(["GET"])
def detalhe_de_referencia(request, chave):
    """O detalhe de um modelo do GPS; com `ancora`, também as datas calculadas (FR-10454).

    **Nada é gravado aqui.** A data viaja no endereço e, depois, no formulário de aplicar: as datas
    que a tabela mostra são as que `aplicar` grava, porque as duas chamam o mesmo deslocamento.
    """
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    oferta = referencia.obter(ator, chave)
    destino = _destino(ator, request.GET.get("edital"))
    ancora = erro_da_ancora = None
    if destino is not None:
        try:
            ancora = _data_da_ancora(request.GET.get("ancora"))
        except ValueError:
            erro_da_ancora = "Informe uma data válida entre 2000 e 2100, como 02/03/2027."
    return render(
        request,
        "interface/modelo_de_referencia.html",
        _contexto_da_referencia(
            request, ator, oferta, destino, ancora=ancora, erro_da_ancora=erro_da_ancora
        ),
    )


@require_http_methods(["POST"])
def aplicar_referencia(request, chave):
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = _destino(ator, request.POST.get("edital"))
    if destino is None:
        raise Http404
    confirmada = bool(request.POST.get("confirmar_troca"))
    chave_idempotencia = request.POST.get("chave_idempotencia", "")
    ancora_digitada = request.POST.get("ancora", "")
    revisao = _revisao(request)
    try:
        referencia.aplicar_modelo_de_referencia(
            actor=ator,
            edital_id=destino.id,
            chave=chave,
            data_ancora=ancora_digitada,
            expected_revision=revisao if revisao >= 0 else destino.revision,
            idempotency_key=chave_idempotencia,
            correlation_id=getattr(request, "correlation_id", ""),
            substituindo=confirmada,
        )
    except DomainError as exc:
        if exc.status in (403, 404):
            raise
        oferta = referencia.obter(ator, chave)
        if exc.code == "draft_not_empty" and not confirmada:
            # A confirmação da `188`, com a âncora atravessando-a num oculto: confirmar é pedir a
            # mesma aplicação, com as mesmas datas.
            return render(
                request,
                "interface/modelo_de_edital_confirmar.html",
                {
                    "acao": reverse("interface:modelo-de-referencia-aplicar", args=[chave]),
                    "modelo": oferta.modelo,
                    "destino": destino,
                    "descarte": o_que_sera_descartado(destino),
                    "chave_idempotencia": chave_idempotencia,
                    "revisao": destino.revision,
                    "ancora": ancora_digitada,
                    "voltar": _com_destino("interface:modelo-de-referencia", [chave], destino),
                },
            )
        try:
            ancora = _data_da_ancora(ancora_digitada)
        except ValueError:
            ancora = None
        # A recusa junto do campo quando é do campo (UX-2105); a do domínio, no topo do detalhe.
        do_campo = exc.campo == "ancora"
        return render(
            request,
            "interface/modelo_de_referencia.html",
            _contexto_da_referencia(
                request,
                ator,
                oferta,
                destino,
                ancora=ancora,
                erro=None if do_campo else exc.detail,
                erro_da_ancora=exc.detail if do_campo else None,
            ),
            status=exc.status if exc.status in (409, 412, 422) else 200,
        )
    return redirect(f"{_composicao(destino)}?salvo=modelo")
