"""As páginas do serviço de IA, dentro da administração do assistente (252).

**Três passos** — conexão, modelo e conferência — e dois gestos sobre o que já está em uso: trocar a
chave e mudar os limites. A regra é toda do app `ia`; aqui se decide que página a pessoa vê.

**A chave digitada não volta** (FR-15615): nem na recusa, nem escondida num campo. O formulário
volta com o endereço, e o campo da chave, vazio. `sensitive_post_parameters` a tira também do
relatório de erro.

**A página principal não chama o serviço** (FR-15639). As destas rotas chamam: o segundo passo lista
os modelos ao abrir, e cada `avancar` faz no máximo uma conversa com o modelo.
"""

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods

from processo_seletivo.ia.application import conferencia as conferencias
from processo_seletivo.ia.application import configuracao, experimento, servico
from processo_seletivo.ia.application.acesso import exigir
from processo_seletivo.ia.domain import falhas, nomes
from processo_seletivo.interface import identidade
from processo_seletivo.shared.api.problems import DomainError

PRINCIPAL = "interface:administracao-do-assistente"

ROTULO_DO_ITEM = {
    nomes.FORMATO: "Responde no formato do GPS",
    nomes.LEITURA: "Lê um Edital inteiro",
    nomes.CONTAGEM: "A contagem do texto confere",
    nomes.MESMO_MODELO: "Responde sempre o mesmo modelo",
    nomes.NO_IFES: "O texto fica na rede do Ifes",
    nomes.TEMPO: "Responde a tempo",
}
ROTULO_DO_RESULTADO = {
    nomes.APROVADO: ("Aprovado", "operacional"),
    nomes.REPROVADO: ("Reprovado", "falha"),
    nomes.NAO_COMPROVADO: ("Não comprovado", "nao-verificado"),
}
ROTULO_DA_OPERACAO = {
    nomes.OPERACAO_CONFIGURAR: "Serviço de IA configurado",
    nomes.OPERACAO_TROCAR_A_CHAVE: "Chave de acesso substituída",
    nomes.OPERACAO_LIMITES: "Limites do serviço de IA mudados",
}


def _ator(request):
    """O ator, já conferido, ou `None` quando ninguém entrou. Antes de ler qualquer coisa."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None
    exigir(ator)
    return ator


def pagina(*metodos):
    """Só quem administra, sem cache, e a recusa de acesso antes de tudo."""

    def decorar(funcao):
        def view(request, **parametros):
            ator = _ator(request)
            if ator is None:
                return identidade.pedir_identificacao(request)
            return funcao(request, ator, **parametros)

        view.__name__, view.__doc__ = funcao.__name__, funcao.__doc__
        return never_cache(require_http_methods(metodos)(view))

    return decorar


def _correlacao(request):
    return getattr(request, "correlation_id", "")


def _de_volta(feito=""):
    return redirect(reverse(PRINCIPAL) + (f"?feito={feito}" if feito else ""))


def _relancar(recusa):
    if recusa.status in (403, 404):
        raise recusa


# --- O que a página principal mostra ------------------------------------------------------------


def leitura():
    """O serviço para a página principal, sem chamá-lo; `None` sem configuração pela interface."""
    configurada = servico.ultima()
    if configurada is None:
        return None
    estado = configurada.estado
    legivel = servico.chave_legivel(configurada)
    if not legivel:
        situacao = "chave-ilegivel"
    elif estado.suspenso_em is not None:
        situacao = "suspenso"
    elif estado.falha == falhas.CHAVE_RECUSADA:
        situacao = "chave-recusada"
    elif estado.falha:
        situacao = "sem-resposta"
    else:
        situacao = "em-uso"
    return {
        "configuracao": configurada,
        "estado": estado,
        "situacao": situacao,
        "frase_da_falha": configuracao.FRASES.get(estado.falha, ""),
        "nao_comprovados": [
            {"rotulo": ROTULO_DO_ITEM[item], **configurada.itens[item]}
            for item in nomes.ITENS
            if configurada.itens.get(item, {}).get("resultado") == nomes.NAO_COMPROVADO
        ],
        "aprovados": sum(
            item["resultado"] == nomes.APROVADO for item in configurada.itens.values()
        ),
        "itens": len(nomes.ITENS),
        "contexto": conferencias.em_mil(configurada.contexto),
    }


def atos():
    """As configurações para o histórico da página, da mais recente para a mais antiga."""
    from processo_seletivo.ia.models import ConfiguracaoDoServico

    return [
        {
            "quando": item.criado_em,
            "ato": ROTULO_DA_OPERACAO.get(item.operacao, item.operacao),
            "onde": f"Modelo {item.modelo}",
            "quem": item.autor,
            "motivo": item.motivo,
        }
        for item in ConfiguracaoDoServico.objects.order_by("-ordem")
    ]


# --- Os três passos
# --------------------------------------------------------------------------------


@sensitive_post_parameters("chave")
@sensitive_variables("chave")
def conexao(request):
    return _conexao(request)


@pagina("GET", "POST")
def _conexao(request, ator):
    recusa, status = None, 200
    if request.method == "POST":
        try:
            guardada = configuracao.conectar(
                ator,
                endereco=request.POST.get("endereco", ""),
                chave=request.POST.get("chave", ""),
                correlation_id=_correlacao(request),
            )
        except DomainError as recusada:
            _relancar(recusada)
            recusa, status = recusada, recusada.status
        else:
            return redirect("interface:servico-de-ia-modelo", chave_id=guardada.id)
    em_uso = servico.ultima()
    return render(
        request,
        "interface/servico_de_ia_conexao.html",
        {
            "passo": 1,
            "endereco": request.POST.get("endereco", em_uso.endereco if em_uso else ""),
            "recusa": recusa,
            "em_uso": em_uso,
        },
        status=status,
    )


@pagina("GET", "POST")
def modelo(request, ator, chave_id):
    chave = configuracao.chave_utilizavel(ator, chave_id)
    recusa, status, modelos = None, 200, []
    if request.method == "POST":
        try:
            nova = conferencias.iniciar(ator, chave=chave, modelo=request.POST.get("modelo", ""))
        except DomainError as recusada:
            _relancar(recusada)
            recusa, status = recusada, recusada.status
        else:
            return redirect("interface:servico-de-ia-conferencia", conferencia_id=nova.id)
    if recusa is None or recusa.code == nomes.MODELO_INVALIDO:
        try:
            modelos = configuracao.modelos(ator, chave)
        except DomainError as recusada:
            recusa, status = recusada, recusada.status
    em_uso = servico.ultima()
    atual = em_uso.modelo if em_uso else ""
    conversam = [oferta for oferta in modelos if oferta.conversa]
    linhas = [
        {
            "nome": oferta.nome,
            "le": conferencias.em_mil(oferta.contexto) if oferta.contexto else "",
            "cabe": oferta.contexto is None or oferta.contexto >= conferencias.CONTEXTO_MINIMO,
            "em_uso": oferta.nome == atual,
            "marcado": oferta.nome == (request.POST.get("modelo") or atual) or len(conversam) == 1,
        }
        for oferta in conversam
    ]
    return render(
        request,
        "interface/servico_de_ia_modelo.html",
        {
            "passo": 2,
            "chave": chave,
            "modelos": linhas,
            "outros": len(modelos) - len(conversam),
            "recusa": recusa,
            "troca": em_uso is not None and em_uso.chave_id == chave.id,
        },
        status=status,
    )


def _itens(conferida):
    """Os seis itens na ordem, com o que já se sabe de cada um."""
    linhas = []
    for item in nomes.ITENS:
        dados = conferida.itens.get(item)
        if dados is not None:
            rotulo, classe = ROTULO_DO_RESULTADO[dados["resultado"]]
        elif conferida.estado == nomes.EM_CURSO and conferida.andamento["fase"] == item:
            rotulo, classe, dados = "Conferindo…", "em-curso", {}
        else:
            rotulo, classe, dados = "Na fila", "nao-se-aplica", {}
        linhas.append(
            {
                "nome": ROTULO_DO_ITEM[item],
                "rotulo": rotulo,
                "classe": classe,
                "pede_acao": classe == "falha",
                **dados,
            }
        )
    return linhas


def _contexto_da_conferencia(conferida, *, recusa=None, motivo="", confirmacao=""):
    em_uso = servico.ultima()
    return {
        "passo": 3,
        "conferencia": conferida,
        "itens": _itens(conferida),
        "em_curso": conferida.estado == nomes.EM_CURSO,
        "interrompida": conferida.estado == nomes.INTERROMPIDA,
        "aprovada": conferida.estado == nomes.APROVADA,
        # O convite só aparece quando leva a este modelo, com o que esta conferência apurou.
        "da_para_experimentar": conferida.estado == nomes.APROVADA
        and any(item.conferencia.pk == conferida.pk for item in experimento.conferidos()),
        "reprovada": conferida.estado == nomes.REPROVADA,
        "nao_comprovados": any(
            item["resultado"] == nomes.NAO_COMPROVADO for item in conferida.itens.values()
        ),
        "frase_da_falha": configuracao.FRASES.get(conferida.falha, ""),
        "recado": conferencias.recado(conferida) if conferida.estado == nomes.REPROVADA else "",
        "em_uso": em_uso,
        "recusa": recusa,
        "motivo": motivo,
        "confirmacao": confirmacao,
    }


@pagina("GET", "POST")
def conferencia(request, ator, conferencia_id):
    """O terceiro passo; o POST é a confirmação de usar o modelo aprovado."""
    conferida = conferencias.ler(ator, conferencia_id)
    if request.method == "GET":
        return render(
            request, "interface/servico_de_ia_conferencia.html", _contexto_da_conferencia(conferida)
        )
    motivo = request.POST.get("motivo", "")
    confirmacao = request.POST.get("confirmacao", "")
    try:
        configuracao.usar(
            ator,
            conferencia_id=conferida.id,
            motivo=motivo,
            confirmacao=confirmacao,
            correlation_id=_correlacao(request),
        )
    except DomainError as recusa:
        _relancar(recusa)
        return render(
            request,
            "interface/servico_de_ia_conferencia.html",
            _contexto_da_conferencia(
                conferida, recusa=recusa, motivo=motivo, confirmacao=confirmacao
            ),
            status=recusa.status,
        )
    return _de_volta("configurado")


@pagina("POST")
def avancar(request, ator, conferencia_id):
    """Um item. Com o htmx, volta o trecho da página; sem ele, a página inteira."""
    conferida = conferencias.avancar(ator, conferencia_id)
    if request.headers.get("HX-Request") == "true":
        return render(
            request, "interface/_conferencia_do_servico.html", _contexto_da_conferencia(conferida)
        )
    return redirect("interface:servico-de-ia-conferencia", conferencia_id=conferida.id)


@pagina("POST")
def conferir_de_novo(request, ator):
    """Confere o modelo em uso, com a chave em uso."""
    em_uso = servico.ultima()
    if em_uso is None:
        return redirect("interface:servico-de-ia-conexao")
    try:
        nova = conferencias.iniciar(ator, chave=em_uso.chave, modelo=em_uso.modelo)
    except DomainError as recusa:
        _relancar(recusa)
        return _recusada(request, recusa)
    return redirect("interface:servico-de-ia-conferencia", conferencia_id=nova.id)


def _recusada(request, recusa) -> HttpResponse:
    from processo_seletivo.interface.habilitacao_do_assistente import mostrar

    return mostrar(request, recusa=recusa)


@pagina("POST")
def abandonar(request, ator):
    """Cancelar no meio apaga a chave que acabou de ser digitada (FR-15616)."""
    configuracao.abandonar(ator)
    return _de_volta()


# --- O que já está em uso -------------------------------------------------------------------------


@sensitive_post_parameters("chave")
@sensitive_variables("chave")
def chave(request):
    return _chave(request)


@pagina("GET", "POST")
def _chave(request, ator):
    em_uso = servico.ultima()
    if em_uso is None:
        return redirect("interface:servico-de-ia-conexao")
    recusa, status = None, 200
    if request.method == "POST":
        try:
            configuracao.trocar_a_chave(
                ator,
                chave=request.POST.get("chave", ""),
                motivo=request.POST.get("motivo", ""),
                correlation_id=_correlacao(request),
            )
        except DomainError as recusada:
            _relancar(recusada)
            recusa, status = recusada, recusada.status
        else:
            return _de_volta("chave")
    return render(
        request,
        "interface/servico_de_ia_chave.html",
        {"em_uso": em_uso, "recusa": recusa, "motivo": request.POST.get("motivo", "")},
        status=status,
    )


@pagina("GET", "POST")
def limites(request, ator):
    em_uso = servico.ultima()
    if em_uso is None:
        return redirect("interface:servico-de-ia-conexao")
    recusa, status = None, 200
    if request.method == "POST":
        try:
            configuracao.mudar_limites(
                ator,
                espera=request.POST.get("espera", ""),
                simultaneas=request.POST.get("simultaneas", ""),
                motivo=request.POST.get("motivo", ""),
                correlation_id=_correlacao(request),
            )
        except DomainError as recusada:
            _relancar(recusada)
            recusa, status = recusada, recusada.status
        else:
            return _de_volta("limites")
    return render(
        request,
        "interface/servico_de_ia_limites.html",
        {
            "em_uso": em_uso,
            "recusa": recusa,
            "espera": request.POST.get("espera", em_uso.espera),
            "simultaneas": request.POST.get("simultaneas", em_uso.simultaneas),
            "motivo": request.POST.get("motivo", ""),
            "faixas": nomes,
        },
        status=status,
    )
