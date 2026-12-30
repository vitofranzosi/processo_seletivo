"""A conferência e o registro em lote do aceite de quem já teve tudo conferido (251).

**Ler não grava nada, nem na sessão.** A forma é a da página do não atendimento em lote: ela é a
resposta do pedido, e só `etapa=confirmar` pratica o ato. Módulo próprio, com as portas de `views`.
"""

from uuid import uuid4

from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from processo_seletivo.interface import (
    camadas_do_portal,
    conducao_da_convocacao,
    conferencia_do_texto,
    identidade,
    pessoa_da_conferencia,
    quadro_da_convocacao,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

#: As caixas de quem tem o prazo encerrado e as de quem ainda está nele. **Dois nomes de campo**: as
#: segundas só valem com a opção (251, FR-15512), e isso funciona sem script.
ENCERRADAS, NO_PRAZO = "encerrada", "no_prazo"


@require_http_methods(["GET", "POST"])
def confirmar_vagas_em_lote(request, edital_id, marco_id):
    from processo_seletivo.convocacao.application import confirmar_vagas as nucleo
    from processo_seletivo.convocacao.application import fluxo
    from processo_seletivo.interface import views
    from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes

    ator, edital, _ = views._edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    dados = request.POST if request.method == "POST" else request.GET
    lista_id = views._recorte_pedido(edital, marco_id, dados.get("lista"))
    perfil_id = views._perfil_do_marco(edital, marco_id)
    chave = request.POST.get("chave") or uuid4().hex
    pedido = _Pedido(request.POST) if request.method == "POST" else None
    confirmar = request.POST.get("etapa") == "confirmar"

    def registrar():
        declarado = nucleo.confirmar(
            actor=ator,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=perfil_id,
            marco_id=marco_id,
            lista_id=lista_id,
            escolhidas=pedido.escolhidas,
            incluir_no_prazo=pedido.incluir_no_prazo,
            ciencia_das_inaplicabilidades=pedido.ciente,
            complemento=pedido.complemento,
            avisar=pedido.avisar,
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
            idempotency_key=chave,
        )
        # Só o que a tela seguinte diz: mil desfechos não cabem numa sessão.
        request.session["resultado_da_convocacao"] = views._serializavel(
            {
                "confirmadas": len(declarado["desfechos"]),
                "apuracaoSeguinte": declarado["apuracaoSeguinte"],
                "apuracaoPendente": declarado["apuracaoPendente"],
                "avisos": declarado.get("avisos"),
            }
        )
        request.session["acao_da_convocacao"] = "vagas_confirmadas"
        return redirect(views._grupo_do_quadro(edital.id, marco_id, lista_id, ""))

    # A chave concluída vai primeiro: depois do registro o grupo está vazio, e recompor a página
    # recusaria o duplo clique sobre um ato que aconteceu.
    if confirmar and fluxo.gesto_ja_concluido(actor=ator, chave=chave, operation=nucleo.GESTO):
        return registrar()
    pagina = {"edital": edital, "marco_id": marco_id, "lista_id": lista_id, "chave": chave}
    try:
        ensure_processo_accepts_changes(edital.processo)
    except DomainError as erro:
        return _responder(request, pagina, recusa=erro)

    def compor():
        return _compor(
            nucleo.previa(edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id),
            pedido,
            endereco=lambda convocacao: views._url_da_pessoa(
                edital.id,
                marco_id,
                convocacao,
                lista_id,
                quadro_da_convocacao.Consulta(grupo="prontas"),
            ),
            grupo=lambda codigo: (
                views._grupo_do_quadro(edital.id, marco_id, lista_id, codigo) + "#chamadas"
            ),
        )

    lote = compor()
    recusa, texto_mudou = None, False
    if confirmar:
        texto_mudou = request.POST.get("texto_conferido") != lote["resumo_do_texto"]
        if not texto_mudou:
            try:
                return registrar()
            except DomainError as erro:
                recusa = erro
                lote = compor()
    if not lote["pessoas"] and recusa is None:
        request.session["erro_da_convocacao"] = "Ninguém está pronto para confirmação nesta lista."
        return redirect(views._grupo_do_quadro(edital.id, marco_id, lista_id, ""))
    return _responder(request, {**pagina, **lote}, recusa=recusa, texto_mudou=texto_mudou)


class _Pedido:
    """O que o formulário trouxe. Cada caixa leva `convocação:resumo`."""

    def __init__(self, dados):
        self.incluir_no_prazo = dados.get("incluir_no_prazo") == "1"
        self.ciente = dados.get("ciencia_das_inaplicabilidades") == "1"
        self.avisar = dados.get("avisar") == "1"
        self.complemento = (dados.get("complemento") or "").strip()
        encerradas, no_prazo = dados.getlist(ENCERRADAS), dados.getlist(NO_PRAZO)
        #: Tudo o que veio marcado, para a página voltar como estava.
        self.marcadas = {valor.partition(":")[0] for valor in (*encerradas, *no_prazo)}
        valem = [*encerradas, *(no_prazo if self.incluir_no_prazo else ())]
        self.escolhidas = [tuple(valor.partition(":")[::2]) for valor in valem]


def _compor(previa, pedido, *, endereco, grupo):
    linhas = previa["linhas"]
    complemento = pedido.complemento if pedido is not None else ""
    for linha in linhas:
        identidade_da_linha = str(linha["convocacao"].id)
        # **Na volta, quem não veio marcado fica sem marca** (FR-15515): inclusive quem ficou pronto
        # depois de a página abrir, que ninguém escolheu.
        linha["marcada"] = pedido is None or identidade_da_linha in pedido.marcadas
        linha["valor"] = f"{identidade_da_linha}:{linha['resumo_do_aceite']}"
        linha["url_da_pessoa"] = endereco(identidade_da_linha)
        documentos = linha["resposta"].documentos
        linha["ultima_conferencia"] = max(
            (x.conferencia for x in documentos.pedidos if x.conferencia is not None),
            key=lambda c: c.conferido_em,
            default=None,
        )
    textos = _textos(linhas, complemento)
    comuns = quadro_da_convocacao.pedidos_em_comum(linhas)
    encerradas = [x for x in linhas if not x["no_prazo"]]
    no_prazo = [x for x in linhas if x["no_prazo"]]
    incluir = pedido is not None and pedido.incluir_no_prazo
    vencimentos = {x["convocacao"].vencimento for x in linhas}
    return {
        "pessoas": linhas,
        "encerradas": encerradas,
        "no_prazo": no_prazo,
        "todas_no_prazo": bool(no_prazo) and not encerradas,
        "escolhidas": sum(1 for x in linhas if x["marcada"] and (not x["no_prazo"] or incluir)),
        "varia_o_vencimento": len(vencimentos) > 1,
        "vencimento": next(iter(vencimentos)) if len(vencimentos) == 1 else None,
        "inaplicaveis": _inaplicaveis(linhas),
        "textos": textos,
        "resumo_do_texto": conferencia_do_texto.resumo(complemento, 0),
        "aviso": pessoa_da_conferencia.aviso_do_resultado(
            x["convocacao"].inscricao_id for x in linhas
        ),
        "de_fora": _de_fora(previa["leitura"]["linhas"], grupo),
        "incluir_no_prazo": incluir,
        "ciente": pedido is not None and pedido.ciente,
        "avisar": pedido is not None and pedido.avisar,
        "complemento": complemento,
        **comuns,
    }


def _textos(linhas, complemento):
    """O que cada pessoa vai ler. O fundamento varia com o que consta dela (FR-15525): os iguais se
    dizem uma vez, com quantas o leem."""
    from processo_seletivo.convocacao.domain import fundamento

    quantas = {}
    for linha in linhas:
        texto = fundamento.com_complemento(linha["fundamento_do_aceite"], complemento)
        quantas[texto] = quantas.get(texto, 0) + 1
    return [
        {"quantas": n, "camadas": camadas_do_portal.do_aceite_em_lote(texto)}
        for texto, n in sorted(quantas.items(), key=lambda par: -par[1])
    ]


def _inaplicaveis(linhas):
    """Cada documento considerado não aplicável, a condição e quem tem cada motivo (FR-15513)."""
    grupos = {}
    for linha in linhas:
        for lido in linha["resposta"].documentos.inaplicabilidades:
            motivos = grupos.setdefault((lido.nome, lido.condicao), {})
            motivos.setdefault(lido.conferencia.motivo, []).append(linha["inscricao"]["nome"])
    return [
        {"nome": nome, "condicao": condicao, "motivos": sorted(motivos.items())}
        for (nome, condicao), motivos in grupos.items()
    ]


def _de_fora(linhas, grupo):
    quadro_da_convocacao.classificar(linhas)
    contadas = [
        (sum(1 for x in linhas if x["atendimento"].grupo == codigo), uma, varias, codigo)
        for codigo, uma, varias in (
            ("individual", "se decide uma a uma", "se decidem uma a uma"),
            ("sem_envio", "não enviou nada", "não enviaram nada"),
            ("em_curso", "ainda pode enviar o que falta", "ainda podem enviar o que falta"),
            ("nao_iniciado", "ainda não foi comunicada", "ainda não foram comunicadas"),
        )
    ]
    return {
        "quantas": sum(n for n, *_ in contadas),
        "razoes": [
            {"texto": f"{n} {uma if n == 1 else varias}", "url": grupo(codigo)}
            for n, uma, varias, codigo in contadas
            if n
        ],
    }


def _responder(request, contexto, *, recusa=None, texto_mudou=False):
    from processo_seletivo.interface import views

    edital, marco_id, lista_id = (contexto[k] for k in ("edital", "marco_id", "lista_id"))
    return marcar_como_privada(
        render(
            request,
            "interface/confirmar_vagas.html",
            {
                "pessoas": [],
                **contexto,
                "processo": edital.processo,
                "contexto_do_recorte": conducao_da_convocacao.contexto_do_recorte(
                    edital, marco_id, lista_id
                ),
                "aqui": reverse("interface:confirmar-vagas-em-lote", args=[edital.id, marco_id]),
                "cancelar": views._grupo_do_quadro(edital.id, marco_id, lista_id, "prontas"),
                "recusa": recusa.detail if recusa is not None else "",
                "texto_mudou": texto_mudou,
            },
            status=recusa.status if recusa is not None else 422 if texto_mudou else 200,
        )
    )
