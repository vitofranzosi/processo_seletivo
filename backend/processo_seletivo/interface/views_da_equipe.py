"""A página Equipe do Processo, e os atos dela (250).

Substitui as telas Comissão e Alocação por Etapa da `011`, com a mesma porta: gerir a comissão, ou
presidi-la. **Cada ato é um comando que já existe**, ou um conjunto deles numa transação; aqui só se
lê o formulário, se diz a consequência e se mostra o desfecho.

**Servidor e htmx.** O painel de adicionar e o de substituir são formulários comuns: cada botão
reenvia o que já foi escolhido, e o servidor redesenha. Com o htmx, troca-se só o painel; sem
script, a página inteira volta, e nada se perde (EC-3).
"""

import re
from uuid import uuid4

from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from processo_seletivo.avaliacoes.application import selectors as avaliacao_selectors
from processo_seletivo.avaliacoes.application.substituicao import previa as previa_da_substituicao
from processo_seletivo.avaliacoes.application.substituicao import substituir
from processo_seletivo.comissoes.application import acesso as acesso_da_comissao
from processo_seletivo.comissoes.application import alocacao as alocacao_app
from processo_seletivo.comissoes.application import comissao as comissao_app
from processo_seletivo.comissoes.application import equipe as equipe_app
from processo_seletivo.comissoes.application import selectors as comissao_selectors
from processo_seletivo.comissoes.domain.autorizacao import pode_gerir_comissao
from processo_seletivo.comissoes.models import (
    AlocacaoAConferencia,
    AlocacaoEtapa,
    Funcao,
    MembroComissao,
)
from processo_seletivo.interface import equipe, forms, identidade
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.seguranca.acessos import GERIR as GERIR_ACESSOS
from processo_seletivo.seguranca.application.acessos import (
    PISO_DA_BUSCA,
    TETO_DA_BUSCA,
    nome_legivel,
    pessoas_conhecidas,
    procurar_para_a_comissao,
)
from processo_seletivo.shared.api.problems import DomainError

RESULTADO = "resultado_da_equipe"
CONFERENCIA_ALTERADA = "Conferência dos documentos alterada."


def _para_gerir(request, processo_id):
    # A porta mora em `views`, com as outras da gestão, e é a mesma da Supervisão.
    from processo_seletivo.interface.views import _processo_para_gerir

    return _processo_para_gerir(request, processo_id)


@require_http_methods(["GET"])
def endereco_antigo(request, processo_id):
    """Comissão e Alocação por Etapa viraram esta página (FR-15300)."""
    return redirect(equipe.endereco_de(processo_id, q=request.GET.get("q", "")))


@require_http_methods(["GET", "POST"])
def pagina(request, processo_id):
    ator, processo, _ = _para_gerir(request, processo_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    erro, painel = "", {}
    if request.method == "POST":
        acao = (request.POST.get("acao") or "").strip()
        chave = request.POST.get("chave_idempotencia") or uuid4().hex
        comum = {
            "actor": ator,
            "processo_id": processo.id,
            "idempotency_key": chave,
            "correlation_id": getattr(request, "correlation_id", ""),
        }
        try:
            resposta = _ATOS.get(acao, _ato_desconhecido)(request, processo, ator, comum)
        except DomainError as recusa:
            if recusa.status == 404:
                raise Http404 from recusa
            erro = recusa.detail
            painel = _painel_depois_da_recusa(request, processo, ator, acao)
        else:
            if isinstance(resposta, HttpResponse):
                return resposta
            painel = resposta
        if painel and request.headers.get("HX-Request") == "true":
            # Só o painel, também na recusa: a página inteira entraria **dentro** dele.
            return render(
                request,
                f"interface/_equipe_{painel['nome']}.html",
                {
                    "processo": processo,
                    "p": _com_o_edital(request, processo, painel),
                    "erro_no_painel": erro,
                    "chave_idempotencia": uuid4().hex,
                },
            )
    return _desenhar(request, processo, ator, erro=erro, painel=painel)


def _ato_desconhecido(request, processo, ator, comum):
    raise DomainError("acao_desconhecida", "Esta ação não existe mais. Recarregue a página.", 422)


def _desenhar(request, processo, ator, *, erro="", painel=None):
    contexto = equipe.ler(
        processo,
        ator,
        edital_id=request.GET.get("edital") or request.POST.get("edital") or "",
        busca=(request.GET.get("q") or "").strip(),
        so_sem_atribuicao=request.GET.get("sem") == "1",
        demonstracao=identidade.seletor_disponivel(),
    )
    ver = request.GET.get("ver")
    ver = ver if ver == equipe.RESPONSABILIDADES else equipe.PESSOAS
    if not painel and contexto["aberto"]:
        painel = _painel_do_endereco(request, processo, ator, contexto)
    if painel:
        painel = _com_o_edital(request, processo, painel)
    return render(
        request,
        "interface/equipe.html",
        {
            **contexto,
            "ver": ver,
            "niveis": (
                equipe.por_responsabilidade(contexto, ator)
                if ver == equipe.RESPONSABILIDADES
                else []
            ),
            "conferencia": (
                _conferencia_dos_documentos(processo, contexto["escolhido"])
                if ver == equipe.RESPONSABILIDADES
                else None
            ),
            "busca": (request.GET.get("q") or "").strip(),
            **_papeis_no_processo(request, processo, ator),
            "p": painel,
            "erro": erro,
            "resultado": request.session.pop(RESULTADO, None),
            "chave_idempotencia": uuid4().hex,
        },
    )


def _papeis_no_processo(request, processo, ator):
    """O bloco dos papéis. A demonstração não tem vínculo, e diria que ninguém tem papel nenhum."""
    if identidade.resolucao_institucional(request).pessoa is None:
        return {}
    papeis = equipe.papeis(processo)
    return {
        "papeis": papeis,
        "papeis_que_faltam": [linha["papel"] for linha in papeis if linha["falta"]],
        "administram": acesso_da_comissao.quem_administra_os_acessos(processo.institution_scope),
        "altera": (
            f"{reverse('interface:acessos-conceder')}?processo={processo.pk}"
            if ator.can(GERIR_ACESSOS) and processo.status not in PROCESSO_FINAL
            else ""
        ),
    }


def _com_o_edital(request, processo, painel):
    """O painel volta ao Edital em que a pessoa estava, ao confirmar e ao cancelar."""
    edital = request.POST.get("edital") or request.GET.get("edital") or ""
    return {**painel, "edital": edital, "volta": equipe.endereco(processo, edital=edital)}


def _feito(request, processo, *frases, avisos=(), **parametros):
    """Guarda o que aconteceu e volta à página: com o htmx, por cabeçalho, para trocar tudo."""
    if pode_gerir_comissao(identidade.ator_da_sessao(request), processo) is None:
        # Quem acabou de deixar a presidência não abre mais esta página: a volta a ela seria uma
        # recusa logo depois de o ato dar certo.
        destino = reverse("interface:minhas-etapas") + "?equipe=1"
    else:
        request.session[RESULTADO] = {"frases": list(frases), "avisos": list(avisos)}
        destino = equipe.endereco(processo, edital=request.POST.get("edital", ""), **parametros)
    if request.headers.get("HX-Request") == "true":
        resposta = HttpResponse(status=204)
        resposta["HX-Redirect"] = destino
        return resposta
    return redirect(destino)


# --- as pessoas escolhidas -------------------------------------------------------------------


class Escolhida:
    """Uma pessoa no painel: quem é, e se pode entrar (FR-15307)."""

    def __init__(self, texto, rotulo, pessoa, *, motivo="", ja_integra=False):
        self.subject = pessoa.username if pessoa else texto
        self.nome = rotulo or (nome_legivel(pessoa) if pessoa else texto)
        self.rotulo = rotulo or (nome_legivel(pessoa) if pessoa else "")
        self.email = pessoa.email if pessoa else ""
        self.motivo = motivo
        self.ja_integra = ja_integra
        self.valor = f"{self.subject},{self.rotulo}"


SEM_CONTA = (
    "não entra: ninguém que já entrou no GPS tem este e-mail. Confira o e-mail; se a pessoa ainda "
    "não entrou, peça que entre uma vez com a conta institucional."
)


def _escolhidas(textos, processo):
    """As pessoas do formulário, **resolvidas de novo a cada envio** (FR-15307; 248, FR-15107).

    O que o navegador manda é texto: nenhuma escolha vale por ter estado na tela. Com o seletor de
    demonstração ligado, o texto livre entra, como sempre entrou.
    """
    entradas = {}
    for texto in textos:
        subject, _, rotulo = texto.partition(",")
        if subject.strip():
            entradas.setdefault(subject.strip(), rotulo.strip())
    conhecidas = pessoas_conhecidas(entradas)
    livre = identidade.seletor_disponivel()
    situacoes = acesso_da_comissao.sem_acesso_a_unidade(
        {p.username for p in conhecidas.values()}, processo.institution_scope
    )
    ja = {m.identity_subject for m in comissao_selectors.membros(processo)}
    saida = {}
    for texto, rotulo in entradas.items():
        pessoa = conhecidas.get(texto)
        motivo = ""
        if pessoa is None and not livre:
            motivo = SEM_CONTA
        elif pessoa is not None and pessoa.username in situacoes:
            motivo = f"não entra: está {situacoes[pessoa.username].texto}."
        subject = pessoa.username if pessoa else texto
        saida.setdefault(
            subject, Escolhida(texto, rotulo, pessoa, motivo=motivo, ja_integra=subject in ja)
        )
    return list(saida.values())


def _da_lista_colada(texto):
    """Uma pessoa por linha, com o nome opcional depois da vírgula; ou vários e-mails na linha.

    A linha com mais de um e-mail é a que o programa de correio copia — "Ana <ana@…>; Bia <bia@…>".
    Lida como uma pessoa só, os outros viravam o nome da primeira, em silêncio.
    """
    entradas = []
    for linha in texto.splitlines():
        if linha.count("@") > 1:
            entradas += [f"{email}," for email in re.findall(r"[^\s,;<>()]+@[^\s,;<>()]+", linha)]
            continue
        entradas += [
            f"{identificador},{rotulo}"
            for identificador, rotulo in forms.ler_membros_em_lote({"lista": linha})["entradas"]
        ]
    return entradas


def _achadas(ator, processo, termo, fora):
    """O que a busca devolve ao painel: só nome e e-mail, e o que já está escolhido (FR-15303)."""
    termo = (termo or "").strip()
    if not termo:
        return {"termo": "", "buscou": False}
    pessoas, ha_mais = procurar_para_a_comissao(ator, processo, termo)
    ja = {m.identity_subject for m in comissao_selectors.membros(processo)}
    return {
        "termo": termo,
        "buscou": True,
        "curto": len(termo) < PISO_DA_BUSCA,
        "teto": TETO_DA_BUSCA,
        "ha_mais": ha_mais,
        # A identidade de demonstração é texto livre: não há o que achar, e o texto entra como está.
        "livre": identidade.seletor_disponivel() and not pessoas and len(termo) >= PISO_DA_BUSCA,
        "pessoas": [
            {
                "valor": f"{pessoa.username},{nome_legivel(pessoa)}",
                "nome": nome_legivel(pessoa),
                "email": pessoa.email,
                "ja_integra": pessoa.username in ja,
                "escolhida": pessoa.username in fora,
            }
            for pessoa in pessoas
        ],
    }


# --- os painéis ------------------------------------------------------------------------------


def _etapas_do_processo(processo):
    """As Etapas publicadas, para marcar em lote: `[(chave, nome, edital)]`."""
    grupos = [g for g in comissao_selectors.organizacao(processo) if g["publicado"]]
    return [
        {
            "chave": f"{g['edital'].id}:{e['id']}",
            "nome": e["nome"],
            "edital": g["edital"] if len(grupos) > 1 else None,
        }
        for g in grupos
        for e in g["etapas"]
    ]


def _painel_de_adicionar(request, processo, ator):
    dados = request.POST if request.method == "POST" else {}
    lista = request.POST.getlist if request.method == "POST" else lambda _: []
    textos = lista("escolhida")
    passo = dados.get("passo", "")
    termo = dados.get("termo", "")
    if dados.get("mais"):
        textos, termo = [*textos, dados["mais"]], ""
    elif passo == "colar":
        textos = [*textos, *_da_lista_colada(dados.get("colada", ""))]
    escolhidas = _escolhidas(textos, processo)
    if dados.get("menos"):
        escolhidas = [e for e in escolhidas if e.subject != dados["menos"]]
    etapas = _etapas_do_processo(processo)
    marcadas = set(lista("etapa"))
    if passo == "todas":
        todas = {e["chave"] for e in etapas}
        marcadas = set() if marcadas >= todas else todas
    subjects = {e.subject for e in escolhidas}
    return {
        "nome": "adicionar",
        "escolhidas": escolhidas,
        "entram": sum(1 for e in escolhidas if not e.motivo),
        # Ninguém vem marcado: presidir é escolha de quem monta a equipe (FR-15305).
        "preside": dados.get("preside", "") if dados.get("preside", "") in subjects else "",
        "sem_presidencia": not comissao_selectors.tem_presidente(processo),
        "etapas": [{**e, "marcada": e["chave"] in marcadas} for e in etapas],
        "todas": bool(etapas) and len(marcadas) == len(etapas),
        "colada": dados.get("colada", "") if passo == "procurar" else "",
        **_achadas(ator, processo, termo, subjects),
    }


def _membro(processo, membro_id):
    membros = equipe.identificar(comissao_selectors.membros(processo))
    acesso_da_comissao.marcar(
        membros, processo.institution_scope, demonstracao=identidade.seletor_disponivel()
    )
    membro = next((m for m in membros if str(m.id) == str(membro_id)), None)
    if membro is None:
        raise comissao_app.nao_encontrado()
    return membro, membros


def _painel_da_pessoa(request, processo, ator, membro_id):
    """O que se faz com quem já está na equipe: trocar, passar a presidência ou remover."""
    dados = request.POST if request.method == "POST" else {}
    membro, membros = _membro(processo, membro_id)
    [saida] = _saidas_da_comissao(processo, [membro])
    primeira = not dados.get("passo") and not dados.get("mais") and not dados.get("menos")
    marcadas = set() if primeira else set(request.POST.getlist("alocacao"))
    conferencias = set() if primeira else set(request.POST.getlist("conferencia"))
    etapas = [
        {**e, "id": str(e["alocacao"].id), "marcada": primeira or str(e["alocacao"].id) in marcadas}
        for e in saida["etapas"]
    ]
    confere = [
        {"alocacao": c, "id": str(c.id), "marcada": primeira or str(c.id) in conferencias}
        for c in saida["conferencias"]
    ]
    preside = membro.funcao == Funcao.PRESIDENTE
    # O colega vem de uma lista, e a pessoa de fora, da busca: o mesmo campo recebe os dois.
    colega = dados.get("colega", "") if dados.get("passo") == "colega" else ""
    escolha = colega or dados.get("mais") or ("" if dados.get("menos") else dados.get("entra", ""))
    escolhidas = _escolhidas([escolha], processo) if escolha else []
    entra = escolhidas[0] if escolhidas else None
    passagem = {"passam": 0, "recusadas": 0}
    if entra is not None and not entra.motivo:
        passagem = previa_da_substituicao(
            sai=membro,
            subject=entra.subject,
            alocacoes=[e["alocacao"] for e in etapas if e["marcada"] and e["pendentes"]],
        )
    return {
        "nome": "pessoa",
        "membro": membro,
        # A opção de substituir já aberta: quem veio para isso, ou já está no meio dela.
        "abre": request.method == "POST" or request.GET.get("ato") == "substituir",
        "outros": [m for m in membros if m.id != membro.id],
        "preside": preside,
        "unica_presidencia": preside
        and sum(1 for m in membros if m.funcao == Funcao.PRESIDENTE) == 1,
        "etapas": etapas,
        "conferencias": confere,
        "passa_presidencia": preside and (primeira or dados.get("presidencia") == "1"),
        "deixa": dados.get("destino", "sai") != "fica",
        "entra": entra,
        "passam": [e["nome"] for e in etapas if e["marcada"]]
        + (["Conferência dos documentos"] if any(c["marcada"] for c in confere) else []),
        "pendentes": passagem["passam"],
        "recusadas": passagem["recusadas"],
        "paradas": sum(e["pendentes"] for e in etapas if not e["marcada"]),
        "concluidas": sum(e["concluidas"] for e in etapas),
        # Primeiro quem já está na equipe: trocar entre colegas é o caso comum, e não pede busca.
        "colegas": [
            {"valor": f"{m.identity_subject},{m.display_label}", "nome": m.nome_inequivoco}
            for m in membros
            if m.id != membro.id and equipe.apta(m)
        ],
        **_achadas(
            ator,
            processo,
            "" if dados.get("mais") else dados.get("termo", ""),
            {membro.identity_subject},
        ),
    }


def _painel_da_presidencia(request, processo):
    membros = equipe.identificar(comissao_selectors.membros(processo))
    acesso_da_comissao.marcar(
        membros, processo.institution_scope, demonstracao=identidade.seletor_disponivel()
    )
    return {
        "nome": "presidencia",
        "atuais": [m for m in membros if m.funcao == Funcao.PRESIDENTE],
        "candidatas": [m for m in membros if m.funcao != Funcao.PRESIDENTE and equipe.apta(m)],
    }


def _painel_de_reaproveitar(request, processo, ator):
    origens = equipe.processos_para_reaproveitar(processo, ator)
    pedido = request.POST.get("de") or request.GET.get("de") or ""
    origem = next((o for o in origens if str(o.id) == pedido), None)
    return {
        "nome": "reaproveitar",
        "origens": origens,
        "origem": origem,
        "sem_presidencia": not comissao_selectors.tem_presidente(processo),
        "pessoas": (
            equipe.equipe_a_trazer(origem, processo, demonstracao=identidade.seletor_disponivel())
            if origem
            else []
        ),
    }


def _painel_do_endereco(request, processo, ator, contexto):
    pedido = request.GET.get("painel", "")
    if request.GET.get("pessoa"):
        try:
            return _painel_da_pessoa(request, processo, ator, request.GET["pessoa"])
        except DomainError:
            return {}
    if pedido == "presidencia" and contexto["membros"]:
        return _painel_da_presidencia(request, processo)
    if pedido == "reaproveitar":
        return _painel_de_reaproveitar(request, processo, ator)
    # Sem ninguém, a página já abre pronta para a primeira pessoa (US1, cenário 1).
    if pedido == "adicionar" or not contexto["membros"]:
        return _painel_de_adicionar(request, processo, ator)
    return {}


def _painel_depois_da_recusa(request, processo, ator, acao):
    if acao == "adicionar":
        return _painel_de_adicionar(request, processo, ator)
    if acao == "substituir":
        return _painel_da_pessoa(request, processo, ator, request.POST.get("membro_id"))
    if acao in ("presidencia", "deixar_presidencia"):
        return _painel_da_presidencia(request, processo)
    if acao == "reaproveitar":
        return _painel_de_reaproveitar(request, processo, ator)
    return {}


# --- os atos ---------------------------------------------------------------------------------


def _par(chave):
    edital_id, _, etapa_id = chave.partition(":")
    return edital_id, etapa_id


def _adicionar(request, processo, ator, comum):
    painel = _painel_de_adicionar(request, processo, ator)
    if request.POST.get("passo") != "confirmar":
        return painel
    entram = [e for e in painel["escolhidas"] if not e.motivo]
    fora = [e for e in painel["escolhidas"] if e.motivo]
    if not entram:
        raise DomainError("selecao_vazia", "Nenhuma das pessoas escolhidas pode entrar.", 422)
    if painel["preside"] and painel["preside"] not in {e.subject for e in entram}:
        raise DomainError(
            "presidencia_fora", "Quem você marcou para presidir não pode entrar.", 422
        )
    # Quem preside não recebe as Etapas do lote: nem quem foi marcada agora, nem quem já presidia.
    presidem = {
        m.identity_subject
        for m in comissao_selectors.membros(processo)
        if m.funcao == Funcao.PRESIDENTE
    } | {painel["preside"]}
    avaliam = [e.subject for e in entram if e.subject not in presidem]
    equipe_app.compor(
        **comum,
        entradas=[(e.subject, e.rotulo) for e in entram],
        preside=painel["preside"],
        atuacao={_par(e["chave"]): avaliam for e in painel["etapas"] if e["marcada"]},
    )
    quantas = len(entram)
    return _feito(
        request,
        processo,
        f"{quantas} {'pessoa na equipe' if quantas == 1 else 'pessoas na equipe'}: "
        + ", ".join(e.nome for e in entram[:5])
        + (f" e mais {quantas - 5}" if quantas > 5 else "")
        + ".",
        avisos=[f"{e.nome} {e.motivo}" for e in fora],
    )


def _ja_saiu(request, processo, membro_id):
    """O segundo clique chega depois da saída: o ato deu certo, e não há erro a dizer."""
    try:
        fora = MembroComissao.objects.filter(
            pk=comissao_app.identificador(membro_id), processo=processo, ativo=False
        ).first()
    except DomainError:
        return None
    if fora is None:
        return None
    [fora] = equipe.identificar([fora])
    return _feito(request, processo, f"{fora.nome} não está mais na equipe.")


def _substituir(request, processo, ator, comum):
    if saiu := _ja_saiu(request, processo, request.POST.get("membro_id")):
        return saiu
    painel = _painel_da_pessoa(request, processo, ator, request.POST.get("membro_id"))
    if request.POST.get("passo") != "confirmar":
        return painel
    entra = painel["entra"]
    if entra is None:
        raise DomainError("selecao_vazia", "Escolha quem assume.", 422)
    if entra.motivo:
        raise DomainError("pessoa_indisponivel", f"{entra.nome} {entra.motivo}", 409)
    resultado = substituir(
        **comum,
        sai_id=painel["membro"].id,
        entra=(entra.subject, entra.rotulo),
        alocacoes=[e["id"] for e in painel["etapas"] if e["marcada"]],
        conferencias=[c["id"] for c in painel["conferencias"] if c["marcada"]],
        presidencia=painel["passa_presidencia"],
        deixa_a_comissao=painel["deixa"],
    )
    sai = painel["membro"].nome_inequivoco
    frases = [
        f"{entra.nome} assumiu as atribuições de {sai}."
        if painel["deixa"]
        else f"{entra.nome} assumiu as atribuições escolhidas de {sai}, que continua na equipe."
    ]
    if resultado["passaram"]:
        n = resultado["passaram"]
        frases.append(
            f"{n} {'avaliação pendente passou' if n == 1 else 'avaliações pendentes passaram'} a "
            f"{entra.nome}."
        )
    avisos = [
        f"{m['quantas']} sem avaliador ({m['exemplos']}): {m['motivo']}"
        for m in resultado["motivos"]
    ]
    return _feito(request, processo, *frases, avisos=avisos)


def _presidencia(request, processo, ator, comum):
    escolhida = request.POST.get("membro_id")
    if not escolhida:
        raise DomainError("selecao_vazia", "Escolha quem passa a presidir.", 422)
    nova = equipe_app.passar_presidencia(
        **comum, membro_id=escolhida, preside_junto=request.POST.get("atual") == "junto"
    )
    nova, _ = _membro(processo, nova.id)
    return _feito(request, processo, f"{nova.nome_inequivoco} preside a comissão.")


def _deixar_presidencia(request, processo, ator, comum):
    """Uma das presidências volta a ser membro. A última não: quem recusa é o domínio."""
    membro, _ = _membro(processo, request.POST.get("membro_id"))
    if comissao_app.funcoes.tem_presidente(processo, exceto=membro) is False:
        raise DomainError(
            "comissao_ficaria_sem_presidente", "É a única presidência. Escolha outra antes.", 409
        )
    comissao_app.alterar_funcao(**comum, membro_id=str(membro.id), funcao=Funcao.MEMBRO)
    return _feito(
        request, processo, f"{membro.nome_inequivoco} deixou a presidência e continua na equipe."
    )


def _reaproveitar(request, processo, ator, comum):
    painel = _painel_de_reaproveitar(request, processo, ator)
    if painel["origem"] is None or request.POST.get("passo") != "confirmar":
        return painel
    trazidas = set(request.POST.getlist("traz"))
    marcadas = set(request.POST.getlist("funcao"))
    preside = request.POST.get("preside", "")
    escolhidas = [p for p in painel["pessoas"] if p["pode"] and str(p["membro"].id) in trazidas]
    if not escolhidas:
        raise DomainError("selecao_vazia", "Escolha ao menos uma pessoa.", 422)
    # Reconferidas agora, e não como estavam na tela (FR-15325): quem perdeu a conta ou foi suspensa
    # no meio não está em `pessoas` com `pode`.
    atuacao = {}
    for pessoa in escolhidas:
        for etapa in pessoa["etapas"]:
            if f"{pessoa['membro'].id}:{etapa['nome']}" not in marcadas:
                continue
            for chave in etapa["chaves"]:
                atuacao.setdefault(_par(chave), []).append(pessoa["membro"].identity_subject)
    subjects = {str(p["membro"].id): p["membro"].identity_subject for p in escolhidas}
    if preside and preside not in subjects:
        raise DomainError(
            "presidencia_fora", "Quem você marcou para presidir não está entre as marcadas.", 422
        )
    equipe_app.compor(
        **comum,
        entradas=[(p["membro"].identity_subject, p["membro"].display_label) for p in escolhidas],
        preside=subjects.get(preside, ""),
        atuacao=atuacao,
    )
    quantas = len(escolhidas)
    return _feito(
        request,
        processo,
        f"{quantas} {'pessoa trazida' if quantas == 1 else 'pessoas trazidas'} de "
        f"{painel['origem'].institutional_code}.",
    )


def _coluna_inteira(enviado, processo):
    """O botão "Marcar" da coluna, sem script: marca a coluna, menos para quem preside (FR-15329).

    É a mesma regra da inclusão em lote. Quem preside fica como foi enviado, e se marca à mão.
    """
    dados = enviado.copy()
    coluna = dados.pop("coluna_todos", [""])[0]
    if coluna:
        presidem = {
            str(m.id) for m in comissao_selectors.membros(processo) if m.funcao == Funcao.PRESIDENTE
        }
        avaliam = [m for m in dados.getlist("escopo_membro") if m not in presidem]
        dados.setlist(
            "celula",
            list(dict.fromkeys([*dados.getlist("celula"), *(f"{coluna}:{m}" for m in avaliam)])),
        )
    return dados


def _salvar_matriz(request, processo, ator, comum):
    dados = _coluna_inteira(request.POST, processo)
    if not request.POST.get("confirmado"):
        saidas = _saidas_da_matriz(processo, dados)
        if saidas:
            return _conferir_saida(
                request, processo, saidas, da_comissao=False, chave=comum["idempotency_key"]
            )
    with transaction.atomic():
        # O Edital de sorteio que confere documentos não tem Etapa, e a tabela dele só traz a coluna
        # da conferência. Sem uma nem outra, o comando recusa o envio, como sempre recusou.
        if request.POST.getlist("escopo_etapa") or not request.POST.get("escopo_conferencia"):
            alocacao_app.definir_distribuicao(
                **comum,
                escopo_membros=dados.getlist("escopo_membro"),
                escopo_etapas=dados.getlist("escopo_etapa"),
                marcadas=dados.getlist("celula"),
                coluna_nenhum=dados.get("coluna_nenhum"),
            )
        _salvar_conferencia(request, comum)
    return _feito(request, processo, "Alterações salvas.", q=request.POST.get("q", ""))


def _salvar_conferencia(request, comum):
    """A coluna da conferência, só de quem a tela desenhou editável (FR-15308, EC-2)."""
    edital_id = request.POST.get("escopo_conferencia")
    if not edital_id:
        return
    escopo = set(request.POST.getlist("confere_no_escopo"))
    marcadas = set(request.POST.getlist("confere"))
    atuais = {
        str(a.membro_id): a
        for a in AlocacaoAConferencia.objects.filter(
            edital_id=comissao_app.identificador(edital_id),
            membro__processo_id=comum["processo_id"],
            membro__ativo=True,
            perfil_id__isnull=True,
            ativo=True,
        )
    }
    chave = comum["idempotency_key"]
    for membro_id in sorted(escopo & marcadas - set(atuais)):
        alocacao_app.alocar_a_conferencia(
            **{**comum, "idempotency_key": equipe_app.chave_do_passo(chave, f"c:{membro_id}")},
            membro_id=membro_id,
            edital_id=edital_id,
            perfil_id=None,
        )
    for membro_id in sorted((escopo - marcadas) & set(atuais)):
        alocacao_app.revogar_alocacao_a_conferencia(
            **{**comum, "idempotency_key": equipe_app.chave_do_passo(chave, f"r:{membro_id}")},
            alocacao_id=str(atuais[membro_id].id),
        )


def _remover(request, processo, ator, comum):
    if saiu := _ja_saiu(request, processo, request.POST.get("membro_id")):
        return saiu
    membro, _ = _membro(processo, request.POST.get("membro_id"))
    if not request.POST.get("confirmado"):
        return _conferir_saida(
            request,
            processo,
            _saidas_da_comissao(processo, [membro]),
            da_comissao=True,
            chave=comum["idempotency_key"],
        )
    comissao_app.remover_membro(**comum, membro_id=str(membro.id))
    return _feito(request, processo, f"{membro.nome_inequivoco} saiu da equipe.")


def _remover_alocacao(request, processo, ator, comum):
    alocacao_app.remover_varias_alocacoes(**comum, alocacao_ids=request.POST.getlist("alocacao_id"))
    return _feito(request, processo, "Alocação removida.")


def _alocar_conferencia(request, processo, ator, comum):
    alocacao_app.alocar_a_conferencia(
        **comum,
        membro_id=request.POST.get("membro_id") or "",
        edital_id=request.POST.get("edital") or "",
        perfil_id=request.POST.get("perfil_id") or None,
    )
    return _feito(request, processo, CONFERENCIA_ALTERADA, ver=equipe.RESPONSABILIDADES)


def _revogar_conferencia(request, processo, ator, comum):
    alocacao_app.revogar_alocacao_a_conferencia(
        **comum, alocacao_id=request.POST.get("alocacao_id") or ""
    )
    return _feito(request, processo, CONFERENCIA_ALTERADA, ver=equipe.RESPONSABILIDADES)


_ATOS = {
    "adicionar": _adicionar,
    "substituir": _substituir,
    "presidencia": _presidencia,
    "deixar_presidencia": _deixar_presidencia,
    "reaproveitar": _reaproveitar,
    "distribuir": _salvar_matriz,
    "remover": _remover,
    "remover_alocacao": _remover_alocacao,
    "alocar_conferencia": _alocar_conferencia,
    "revogar_conferencia": _revogar_conferencia,
}


# --- a conferência antes de sair (248) -------------------------------------------------------


def _saidas_da_comissao(processo, membros, *, alocacoes=None):
    """O que cada pessoa deixa, e o que fica parado, antes de confirmar (248, FR-15104, FR-15105).

    `alocacoes` recorta às alocações que saem; sem ele, sai tudo, inclusive a conferência dos
    documentos. É leitura sem trava: entre a tela e a confirmação alguém pode concluir uma
    avaliação, e o que ficar parado aparece no Centro de qualquer modo.
    """
    por_membro = comissao_selectors.etapas_por_membro(processo)
    trabalho = avaliacao_selectors.trabalho_nas_etapas([m.id for m in membros])
    saidas = []
    for membro in membros:
        etapas = []
        for item in por_membro.get(membro.id, []):
            if alocacoes is not None and item["alocacao"].id not in alocacoes:
                continue
            pendentes, concluidas = trabalho.get(
                (membro.id, item["edital"].id, item["etapa_id"]), (0, 0)
            )
            etapas.append({**item, "pendentes": pendentes, "concluidas": concluidas})
        conferencias = (
            list(
                AlocacaoAConferencia.objects.filter(membro=membro, ativo=True)
                .select_related("edital")
                .order_by("criado_em", "id")
            )
            if alocacoes is None
            else []
        )
        saidas.append(
            {
                "membro": membro,
                "etapas": etapas,
                "conferencias": conferencias,
                "pendentes": sum(e["pendentes"] for e in etapas),
                "concluidas": sum(e["concluidas"] for e in etapas),
            }
        )
    return saidas


def _conferir_saida(request, processo, saidas, *, da_comissao, chave):
    """A conferência que as duas saídas mostram: da comissão inteira, ou de Etapas na matriz."""
    # O nome sai da equipe inteira: o homônimo só se reconhece contra os outros (FR-15302).
    nomes = {
        m.id: m.nome_inequivoco for m in equipe.identificar(comissao_selectors.membros(processo))
    }
    for saida in saidas:
        saida["nome"] = nomes.get(saida["membro"].id, "")
    return render(
        request,
        "interface/comissao_saida.html",
        {
            "processo": processo,
            "saidas": saidas,
            "da_comissao": da_comissao,
            "pendentes": sum(s["pendentes"] for s in saidas),
            # O envio volta inteiro, como a tela o montou: na matriz, o escopo e as marcas.
            "campos": [
                (nome, valor)
                for nome, valores in request.POST.lists()
                if nome not in ("csrfmiddlewaretoken", "confirmado", "chave_idempotencia")
                for valor in valores
            ],
            "voltar": equipe.endereco(processo, edital=request.POST.get("edital", "")),
            "da_pessoa": equipe.endereco(
                processo,
                edital=request.POST.get("edital", ""),
                pessoa=saidas[0]["membro"].id,
                ato="substituir",
            ),
            "chave_idempotencia": chave,
        },
    )


def _saidas_da_matriz(processo, dados):
    """As alocações que o envio da matriz encerra e que têm avaliação pendente (FR-15105)."""
    escopo_membros, escopo_etapas = (
        set(dados.getlist("escopo_membro")),
        set(dados.getlist("escopo_etapa")),
    )
    marcadas, vazia = set(dados.getlist("celula")), dados.get("coluna_nenhum") or ""
    saem = []
    for alocacao in AlocacaoEtapa.objects.filter(
        membro__processo=processo, membro__ativo=True, ativo=True
    ).select_related("membro"):
        coluna = f"{alocacao.edital_id}:{alocacao.etapa_id}"
        if str(alocacao.membro_id) not in escopo_membros or coluna not in escopo_etapas:
            continue
        fica = f"{coluna}:{alocacao.membro_id}" in marcadas
        if not fica or coluna == vazia:
            saem.append(alocacao)
    if not saem:
        return []
    membros = list({alocacao.membro_id: alocacao.membro for alocacao in saem}.values())
    saidas = _saidas_da_comissao(processo, membros, alocacoes={alocacao.id for alocacao in saem})
    return [saida for saida in saidas if saida["pendentes"]]


def _conferencia_dos_documentos(processo, edital):
    """Quem confere os documentos da convocação deste Edital, e os Perfis que se podem escolher.

    Só o Edital que pede algum documento na convocação: oferecer a alocação a quem não pede nada
    seria trabalho sem objeto (115, FR-3597; 250, FR-15323).
    """
    from processo_seletivo.editais.domain.documentos import NA_CONVOCACAO, do_momento

    if edital is None:
        return None
    try:
        conteudo = effective_version(edital_id=edital.id).content
    except DomainError:
        return None
    if not do_momento(conteudo.get("documentRequirements"), NA_CONVOCACAO):
        return None
    perfis = {str(p.get("id")): p.get("name") or p.get("code") for p in conteudo["profiles"]}
    alocacoes = list(
        AlocacaoAConferencia.objects.filter(edital=edital, ativo=True, membro__ativo=True)
        .select_related("membro")
        .order_by("criado_em", "id")
    )
    membros = equipe.identificar(comissao_selectors.membros(processo))
    nomes = {m.id: m.nome_inequivoco for m in membros}
    return {
        "perfis": [{"id": k, "nome": v} for k, v in perfis.items()],
        "alocacoes": [
            {
                "id": a.id,
                "nome": nomes.get(a.membro_id, ""),
                "perfil": perfis.get(str(a.perfil_id or ""), ""),
            }
            for a in alocacoes
        ],
        "membros": membros,
    }
