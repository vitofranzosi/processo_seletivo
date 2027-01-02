"""As vagas de cada lista: a conta que fecha, o motivo da vaga aberta e o próximo passo (277).

**Nenhuma conta nasce aqui.** Os números são os da última definição registrada; quem ocupa, quem não
foi habilitado e quem está na fila vêm da leitura da vaga (`155`); o que falta e o que fazer, da
derivação do Centro (`127`, `267`). Este módulo junta as respostas e as escreve.

**O registrado e o de hoje não se misturam** (FR-18203, FR-18205). Sem definição, não há número
de ocupante: nem zero. Na lista desatualizada, a linha diz o que mudou, e não explica a vaga antiga
com dados novos. A vaga que chegou depois do registro tem coluna própria, para o total fechar
(FR-18201).
"""

from collections import Counter, namedtuple

from django.urls import reverse

from processo_seletivo.convocacao.application import selectors as convocacao
from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface.agora_na_classificacao import AMPLA
from processo_seletivo.interface.templatetags.interface_extras import contagem
from processo_seletivo.ocupacao.application.acrescimo import RESERVAS
from processo_seletivo.ocupacao.application.destinacao import efetivas_de_hoje
from processo_seletivo.ocupacao.application.selectors import progrediram_em_ordem
from processo_seletivo.ocupacao.domain.destinacao import chave
from processo_seletivo.resultados.models import ResultadoEtapa

SEM_QUADRO, SEM_DEFINICAO = "NO_VACANCY_TABLE", "NOT_APPRAISED"
DEFINIDA, DESATUALIZADA = "CURRENT", "OBSOLETE"

#: O que mudou depois da definição, na língua de quem conduz.
MUDOU = {
    "ordem_sucedida": "a lista foi classificada de novo",
    "corte_obsoleto": "quem avança, ou até quem pode ser chamado, mudou",
    "quadro_retificado": "o quadro de vagas do Edital mudou",
    "movimento_posterior": "vagas passaram de uma lista a outra",
    "efeito_posterior": "alguém entrou numa vaga ou saiu dela",
    "acrescimo_posterior": "uma vaga foi acrescida ou retirada",
    "resultado_posterior": "um resultado mudou",
    "declaracao_posterior": "uma declaração de vaga não preenchida foi feita ou desfeita",
}

#: As causas que mudam quantas vagas a lista tem, e como se diz a que chegou por uma delas só.
DA_QUANTIDADE = ("movimento_posterior", "acrescimo_posterior", "quadro_retificado")
CHEGADA = {
    ("movimento_posterior",): "vaga de outra lista,vagas de outras listas",
    ("acrescimo_posterior",): "vaga acrescida,vagas acrescidas",
}
#: A ampla concorrência só recebe das reservadas; a reservada, a vaga cuja passagem se desfez.
DAS_RESERVADAS = "vaga de uma lista reservada,vagas das listas reservadas"

#: Como se diz que a pessoa deixou de ocupar, pelo desfecho registrado para ela.
SAIDAS = {
    da_convocacao.DESISTENCIA_EXPRESSA: "pessoa desistiu,pessoas desistiram",
    da_convocacao.INDEFERIMENTO: "pessoa chamada foi indeferida,pessoas chamadas foram indeferidas",
    da_convocacao.NAO_ATENDIMENTO: "pessoa não atendeu à chamada,pessoas não atenderam à chamada",
    da_convocacao.RECLASSIFICACAO: "pessoa foi para o fim da fila,pessoas foram para o fim da fila",
    da_convocacao.INERCIA: "pessoa perdeu a vaga por inércia,pessoas perderam a vaga por inércia",
}
DEIXOU = "pessoa deixou a vaga,pessoas deixaram a vaga"

SEM_A_REGRA = (
    "O Edital não diz até quem pode ser chamado, e sem isso o GPS não sabe quem ocupa as vagas."
)

#: O que a pessoa faz agora: um endereço, ou a conferência de todas as listas (`gesto`).
#: `antes` é o que se diz ao lado do botão: que o próximo passo é em outra tela.
Acao = namedtuple("Acao", ("rotulo", "url", "gesto", "antes"), defaults=("", False, ""))
PROXIMO = "Próximo passo:"

#: `vagas` é a soma das outras, menos `a_menos`: as que o Edital retirou depois da definição.
PARCELAS = (
    "vagas",
    "ocupadas",
    "a_ocupar",
    "nao_preenchidas",
    "a_contar",
    "a_menos",
    "indefinidas",
    "sem_concorrente",
)

#: O que todas as listas consultam, lido uma vez.
_Leitura = namedtuple(
    "_Leitura",
    (
        "base",
        "versao",
        "marco",
        "nomes",
        "agora",
        "esperam",
        "sem_resposta",
        "na_ampla",
        "define_em",
        "momento",
    ),
)


def ler(edital, versao, perfil, marco, recortes, *, agora, pode_emitir, define_em="", momento=None):
    """O que a tela mostra, ou o que dá para mostrar quando `agora`, a orientação, não veio.

    `define_em` é o nome da classificação que define as vagas, quando não é esta (133). `momento` é
    o instante da página: perguntado com ele, o que a orientação já leu não se lê de novo.
    """
    nomes = {str(e.get("id")): e.get("name") or "" for e in versao.content.get("stages") or []}
    base = {"edital": edital, "perfil_id": perfil["id"], "marco_id": marco["id"]}
    lida = _Leitura(
        base,
        versao,
        marco,
        nomes,
        agora,
        _sem_resultado(edital, base, marco, recortes, agora),
        _sem_resposta(edital, perfil["id"]),
        _quem_ocupa_a_ampla(recortes),
        define_em,
        momento,
    )
    linhas = [
        _linha(numero, recorte, lida, _mudou_a_conta(recorte, recortes))
        for numero, recorte in enumerate(recortes, 1)
    ]
    totais = {campo: sum(linha[campo] or 0 for linha in linhas) for campo in PARCELAS}
    etapa = _etapa_que_decide(marco, nomes)
    # Com o Processo terminado, todo comando daqui recusa: a tela diz isso, e não manda fazer.
    pode_agir = pode_emitir and (agora is None or agora.ativo)
    frase, complemento = _situacao(
        linhas,
        totais,
        lida.esperam,
        etapa,
        pode_agir=pode_agir,
        reserva=perfil.get("reserveType") in RESERVAS,
    )
    if agora is not None and not agora.ativo:
        complemento = [agora.frase, *complemento]
    if len(linhas) == 1:
        # A lista única não tem tabela: o que o alto já disse inteiro não se repete abaixo.
        linhas[0]["motivos"] = [
            m for m in linhas[0]["motivos"] if not any(m[:-1] in dito for dito in complemento)
        ]
    return {
        "linhas": linhas,
        "uma_so": len(linhas) == 1,
        "totais": totais,
        "alguma_definida": any(linha["estado"] in (DEFINIDA, DESATUALIZADA) for linha in linhas),
        "frase": frase,
        "complemento": complemento,
        "acao": _acao(edital, marco, linhas, lida.esperam, etapa, agora) if pode_agir else None,
        "mesmo_assim": pode_agir and _da_para_definir_antes(linhas, agora),
    }


# --- As contas que já existem ---------------------------------------------------------------------


def _etapa_que_decide(marco, nomes):
    """`(identidade, nome)` da Etapa para onde se avança, ou `None` sem ela."""
    from processo_seletivo.classificacao.domain.faixa import etapa_governada

    alvo = etapa_governada(marco.get("cutRule"))
    return (str(alvo), nomes.get(str(alvo)) or "a Etapa seguinte") if alvo else None


def _sem_resultado(edital, base, marco, recortes, agora):
    """`{lista: {inscrições}}` de quem avançou e ainda não tem resultado na Etapa que decide.

    Nas listas sem definição que a derivação manda esperar, e nas definidas cedo demais, em que um
    titular ainda não tem resultado. As identidades ficam, para contar pessoas, e não participações
    (FR-18206).
    """
    etapa = _etapa_que_decide(marco, {})
    if etapa is None or agora is None:
        return {}
    avancaram = {}
    for recorte in recortes:
        situacao, _ = agora.vagas.get(recorte["listaId"] or "", ("", None))
        espera = recorte["estado"] == SEM_DEFINICAO and situacao == a.DEPOIS
        if recorte["temOrdem"] and (espera or _titulares_sem_resultado(recorte)):
            sequencia, corte, _ = progrediram_em_ordem(**base, lista_id=recorte["listaId"])
            if corte is not None:
                avancaram[recorte["listaId"] or ""] = set(sequencia)
    todas = set().union(*avancaram.values()) if avancaram else set()
    if not todas:
        return {}
    decididas = set(
        ResultadoEtapa.vigentes.filter(
            edital=edital, etapa_id=etapa[0], inscricao_id__in=todas
        ).values_list("inscricao_id", flat=True)
    )
    return {lista: faltam for lista, quem in avancaram.items() if (faltam := quem - decididas)}


def _titulares_sem_resultado(recorte):
    fatos = recorte.get("fatos") or {}
    if recorte["estado"] != DEFINIDA or not recorte["faltando"] or not fatos.get("temCorte"):
        return False
    decididos = fatos["ocupantes"] | fatos["excluidos"] | fatos["eliminados"]
    return any(quem not in decididos for quem in fatos["titulares"])


def _mudou_a_conta(recorte, recortes):
    """A definição está em dia pelos atos, e a conta de hoje daria outro número.

    O resultado da Etapa que sai depois não a desatualiza, por desenho; e quem a definiu antes dele
    lia "0 de 2 têm ocupante" com os dois já habilitados. Com a ampla por atualizar, a reservada
    espera: quem ocupa por lá ainda vai mudar, e a conta desta muda junto.
    """
    if recorte["listaId"] is not None and any(
        r["listaId"] is None and r["estado"] == DESATUALIZADA for r in recortes
    ):
        return False
    hoje = recorte.get("ocupariam")
    return recorte["estado"] == DEFINIDA and hoje is not None and hoje != recorte["ocupadas"]


def _quem_ocupa_a_ampla(recortes):
    """Quem ocupa a ampla pelo registro dela, ou `None` quando ele não existe ou ficou para trás."""
    ampla = next((r for r in recortes if r["listaId"] is None), None)
    if ampla is None or ampla["estado"] != DEFINIDA or ampla.get("empate"):
        return None
    if _mudou_a_conta(ampla, recortes):
        return None
    return (ampla.get("fatos") or {}).get("ocupantes") or set()


def _sem_resposta(edital, perfil_id):
    """Quantas de cada lista têm recurso ou reavaliação sem resposta. A ampla tem todo mundo."""
    from processo_seletivo.recursos.application.selectors import inscricoes_sem_resposta

    pendentes = inscricoes_sem_resposta(edital)
    if not pendentes:
        return {}
    listas = Inscricao.objects.filter(pk__in=pendentes, profile_id=perfil_id).values_list(
        "modality_id", flat=True
    )
    por_lista = Counter(str(lista) for lista in listas if lista)
    por_lista[""] = len(listas)
    return por_lista


# --- Cada lista -----------------------------------------------------------------------------------


def _linha(numero, recorte, lida, mudou):
    lista, estado, vigente = recorte["listaId"], recorte["estado"], recorte["apuracao"]
    publicadas, hoje = (
        efetivas_de_hoje(**lida.base, versao=lida.versao, lista_id=lista)
        if estado != SEM_QUADRO
        else (None, None)
    )
    # Onde atualizar passaria vaga à ampla, sem volta, a linha informa, e a tela não empurra: quando
    # a vaga passa é da regra, e não desta tela.
    atualizar = estado == DESATUALIZADA or (mudou and not recorte.get("cederia"))
    ninguem = bool(recorte.get("semInscrito"))
    linha = {
        **dict.fromkeys(PARCELAS, 0),
        "numero": numero,
        "rotulo": AMPLA if lista is None else recorte["rotulo"],
        "lista_id": lista,
        "estado": estado,
        "vagas": hoje,
        "conta": _conta_das_vagas(recorte, publicadas, hoje),
        "ocupadas": None,
        "a_ocupar": None,
        "espera": "",
        "motivos": [],
        "suplentes": 0,
        #: Não há mais quem ocupe sem outro ato: nem suplente, nem chamado, nem resultado a sair.
        "esgotada": False,
        "impedimento": "",
        "ninguem_concorre": ninguem,
        "atualizar": atualizar,
        #: Quantas vagas atualizar passaria à ampla, sem volta: dito onde se manda atualizar.
        "cederia": (recorte.get("cederia") or 0) if vigente is not None else 0,
    }
    if estado == SEM_QUADRO:
        linha["motivos"] = ["O Edital não publicou vagas para esta lista."]
    elif vigente is None:
        # A vaga declarada não preenchida sem definição: a lista de sorteio em que ninguém concorre.
        linha["nao_preenchidas"] = (recorte.get("fatos") or {}).get("declaradas") or 0
        linha["sem_concorrente" if ninguem else "indefinidas"] = hoje - linha["nao_preenchidas"]
        linha["espera"], linha["motivos"] = _sem_definicao(recorte, lista, lida)
        linha["motivos"] += _declaradas(linha["nao_preenchidas"])
    else:
        diferenca = hoje - vigente.efetivas
        linha.update(
            ocupadas=vigente.ocupadas,
            a_ocupar=vigente.faltando,
            nao_preenchidas=vigente.nao_preenchidas,
            a_contar=max(diferenca, 0),
            a_menos=max(-diferenca, 0),
        )
        if estado == DESATUALIZADA:
            linha["motivos"] = [*_o_que_mudou(recorte, diferenca), *_ao_atualizar(linha)]
        else:
            _explicar(linha, recorte, vigente, lida, mudou)
    if not ninguem and not lida.define_em and not linha["espera"] and recorte.get("temOrdem"):
        # Na lista definida, só o empate segura o que vem depois; refazê-la não é preciso.
        if estado != DEFINIDA or recorte.get("empate") and linha["a_ocupar"]:
            linha["impedimento"] = recorte.get("impedimentoDaApuracao") or ""
    vaga = recorte.get("vaga") or {}
    linha["resolver"] = bool(vaga.get("disponivel"))
    linha["pede_mais"] = bool(
        linha["esgotada"]
        and recorte["faixaDisponivel"]
        and recorte["continuacaoAdmitida"]
        and not (vaga.get("disponivel") or vaga.get("impedimentos") or vaga.get("reversao"))
    )
    linha["aberta"] = bool(
        atualizar or linha["resolver"] or linha["pede_mais"] or recorte["alemDasVagas"]
    )
    recursos = lida.sem_resposta.get(str(lista or ""), 0) if lida.sem_resposta else 0
    if recursos:
        linha["motivos"].append(
            contagem(recursos, "inscrição tem,inscrições têm")
            + " recurso ou reavaliação sem resposta."
        )
    return linha


def _conta_das_vagas(recorte, publicadas, hoje):
    """ "10 do Edital, mais 3 recebidas": só quando a quantidade de hoje difere (FR-18202)."""
    if hoje is None or hoje == publicadas:
        return ""
    acrescidas = recorte.get("acrescidas") or 0
    de_lista = hoje - publicadas - acrescidas
    partes = [f"{publicadas} do Edital"]
    if de_lista > 0:
        partes.append("mais " + contagem(de_lista, "recebida,recebidas"))
    if de_lista < 0:
        destino = "à ampla concorrência" if recorte["listaId"] else "a outra lista"
        partes.append("menos " + contagem(-de_lista, "passada,passadas") + f" {destino}")
    if acrescidas:
        partes.append("mais " + contagem(acrescidas, "acrescida depois,acrescidas depois"))
    return ", ".join(partes)


def _sem_definicao(recorte, lista, lida):
    """`(o que se espera, motivos)` da lista sem definição registrada."""
    if recorte.get("semInscrito"):
        return "", ["Ninguém concorre por esta lista."]
    if lida.define_em:
        return "", [f"As vagas se definem em {lida.define_em}."]
    motivos = []
    if recorte.get("cederia"):
        motivos.append(
            contagem(recorte["cederia"], "vaga desta lista passará,vagas desta lista passarão")
            + " à ampla concorrência ao definir. É a regra deste Edital, e a passagem não se "
            "desfaz."
        )
    faltam = lida.esperam.get(lista or "")
    if faltam:
        return contagem(len(faltam), "pessoa sem resultado,pessoas sem resultado"), motivos
    if not recorte.get("temOrdem"):
        return "", ["Falta classificar esta lista."]
    if lida.agora is not None and not lida.agora.ativo:
        return "", ["A ocupação não foi definida."]
    if recorte.get("impedimentoDaApuracao"):
        return "", [_a_causa(recorte)]
    vagas = lida.agora.vagas if lida.agora is not None else {}
    situacao, espera = vagas.get(lista or "", ("", None))
    if situacao in (a.DEPOIS, a.AGUARDA) and espera is not None and espera.texto:
        return espera.texto, motivos
    return "", ["Pronta para definir.", *motivos]


def _a_causa(recorte):
    """A primeira frase do impedimento. A explicação inteira vai no alto, uma vez, e no detalhe da
    lista: com nove listas à espera de um empate só, a tabela repetia sete vezes o parágrafo."""
    return recorte["impedimentoDaApuracao"].split(". ")[0].removesuffix(".") + "."


def _o_que_mudou(recorte, diferenca):
    """O que aconteceu depois da definição, com as vagas que ela não contou (FR-18205)."""
    codigos = list(dict.fromkeys(recorte["causasDeObsolescencia"]))
    motivos = []
    causa = tuple(c for c in codigos if c in DA_QUANTIDADE)
    if diferenca > 0 and (chegada := CHEGADA.get(causa)):
        if recorte["listaId"] is None and causa == ("movimento_posterior",):
            chegada = DAS_RESERVADAS
        # A causa que mudou a quantidade se diz com ela, uma vez só.
        motivos.append(f"Recebeu {contagem(diferenca, chegada)} depois da definição.")
        codigos = [c for c in codigos if c not in DA_QUANTIDADE]
    causas = [MUDOU[c] for c in codigos if c in MUDOU]
    if causas:
        motivos.append(f"Desde a definição, {_juntar(causas)}.")
    return motivos or ["Algo mudou desde a definição."]


def _ao_atualizar(linha):
    if not linha["cederia"]:
        return []
    passaria = contagem(linha["cederia"], "vaga passaria,vagas passariam")
    return [f"Ao atualizar, {passaria} à ampla concorrência, e isso não se desfaz."]


def _declaradas(quantas):
    declaradas = "vaga declarada não preenchida,vagas declaradas não preenchidas"
    return [contagem(quantas, declaradas) + "."] if quantas else []


def _explicar(linha, recorte, vigente, lida, mudou):
    """Os motivos da lista definida e em dia, pelo que os registros comprovam (FR-18204)."""
    motivos = linha["motivos"] = _declaradas(vigente.nao_preenchidas)
    if recorte["alemDasVagas"]:
        motivos.append(
            contagem(recorte["alemDasVagas"], "pessoa além das vagas,pessoas além das vagas") + "."
        )
    if mudou:
        motivos.append("A conta mudou depois da definição, por um resultado ou por outra lista.")
        motivos += _ao_atualizar(linha)
        return
    if not vigente.faltando:
        # Zero vaga não é lista completa: as dela passaram a outra, ou o Edital não deu nenhuma.
        if not motivos:
            motivos.append("Completa." if vigente.efetivas else "Não há vaga nesta lista.")
        return
    fatos = recorte["fatos"]
    if recorte.get("empate"):
        # O empate veio depois da definição: até ele se resolver, não se sabe quem é suplente.
        motivos.append(_a_causa(recorte))
        return
    if not recorte["faixaDisponivel"]:
        motivos.append(SEM_A_REGRA)
        return
    if not fatos["temCorte"]:
        motivos.append(
            "Falta definir "
            + (
                "quem avança."
                if _etapa_que_decide(lida.marco, {})
                else "até quem pode ser chamado."
            )
        )
        return
    if recorte.get("ocupariam") not in (None, vigente.ocupadas):
        # Só chega aqui a reserva que espera a ampla: a conta dela muda depois da de lá.
        motivos.append("A conta desta lista muda depois de atualizada a ampla concorrência.")
        return
    if not fatos["posicoes"]:
        motivos.append("Ninguém tem posição nesta lista.")
        return
    contexto = convocacao.contexto_do_recorte(
        **lida.base, lista_id=recorte["listaId"], at=lida.momento
    )
    fora = [quem for quem in fatos["titulares"] if quem not in fatos["ocupantes"]]
    ocupam, perdidas, a_espera = _os_da_ampla(recorte, fatos, lida.na_ampla)
    da_lista, pendentes = _quem_nao_ocupa([*fora, *perdidas], fatos, contexto, lida.nomes)
    motivos += da_lista
    if ocupam:
        motivos.append(
            contagem(ocupam, "pessoa da lista já ocupa,pessoas da lista já ocupam")
            + " vaga da ampla concorrência."
        )
    if a_espera:
        motivos.append(
            contagem(a_espera, "pessoa da lista conta,pessoas da lista contam")
            + " na ampla concorrência, que não está definida em dia."
        )
    suplentes, chamados, presos = (len(grupo) for grupo in a_fila(contexto))
    linha["suplentes"] = suplentes
    if suplentes:
        habilitados = contagem(suplentes, "suplente habilitado,suplentes habilitados")
        motivos.append(f"Há {habilitados} na fila.")
    if chamados:
        motivos.append(
            contagem(chamados, "suplente já chamado,suplentes já chamados") + ", sem desfecho."
        )
    if presos:
        motivos.append(
            contagem(presos, "suplente ainda não pode,suplentes ainda não podem")
            + " ser chamado"
            + ("" if presos == 1 else "s")
            + " por esta lista."
        )
    if not suplentes and not chamados and not presos:
        motivos.append("Não há suplente habilitado na fila.")
        linha["esgotada"] = not pendentes


def _os_da_ampla(recorte, fatos, na_ampla):
    """`(quantos ocupam a ampla, quem conta nela e não ocupa, quantos esperam a definição dela)`.

    A conta da reserva deixa de fora quem é titular da ampla, **também o eliminado** (R-002 da
    `095`). Dizer que ele ocupa seria falso: ele entra nos motivos pela causa dele.
    """
    if recorte["listaId"] is None:
        return 0, [], 0
    contam = {chave(i) for i in fatos["progrediram"]} & fatos["ocupantesDaAmpla"]
    ocupam = contam & na_ampla if na_ampla is not None else set()
    sairam = fatos["excluidos"] | fatos["eliminados"]
    resto = contam - ocupam
    perdidas = [q for q in resto if q in sairam or q not in fatos["habilitadas"]]
    a_espera = len(resto) - len(perdidas) if na_ampla is None else 0
    return len(ocupam), sorted(perdidas, key=str), a_espera


def a_fila(contexto, *, ocupam=None, titulares=None):
    """`(suplentes a chamar, já chamados sem desfecho, os que não podem ser chamados aqui)`, em
    ordem.

    É a fila da tela vizinha, sem quem já tem vaga: dita por outra conta, ela oferecia o suplente
    que já tinha sido chamado (SC-11201). `ocupam` e `titulares` vêm de quem confere uma definição
    que ainda não existe; sem eles, são os da registrada.
    """
    ocupam = {chave(i) for i in (contexto["ocupando"] if ocupam is None else ocupam)}
    titulares = {chave(i) for i in (contexto["titulares"] if titulares is None else titulares)}
    # O titular reclassificado deixou a vaga e voltou ao fim da fila: conta como quem está nela.
    fila = [quem for i in contexto["fila"] if (quem := chave(i)) not in ocupam]
    impedidos = {chave(i) for i in (*contexto["semVerificacao"], *contexto["noutraLista"])}
    chamados = sorted({chave(i) for i in contexto["emAberto"]} - ocupam - titulares)
    return (
        [quem for quem in fila if quem not in impedidos],
        chamados,
        [quem for quem in fila if quem in impedidos],
    )


def _quem_nao_ocupa(fora, fatos, contexto, nomes):
    """`(motivos, quantas sem resultado)` de quem teria a vaga e não a ocupa."""
    sairam = [quem for quem in fora if quem in fatos["excluidos"]]
    restantes = [quem for quem in fora if quem not in fatos["excluidos"]]
    eliminados = [quem for quem in restantes if quem in fatos["eliminados"]]
    etapa = nomes.get(str(fatos["governada"] or "")) or ""
    motivos = [
        contagem(quantas, palavras) + "." for palavras, quantas in _saidas(sairam, contexto).items()
    ]
    da_etapa = {chave(i) for i in (fatos["eliminadosPorEtapa"].get(fatos["governada"]) or ())}
    na_etapa = [quem for quem in eliminados if quem in da_etapa]
    if na_etapa:
        motivos.append(
            contagem(len(na_etapa), "pessoa não foi habilitada,pessoas não foram habilitadas")
            + (f" em {etapa}." if etapa else ".")
        )
    if len(eliminados) > len(na_etapa):
        motivos.append(
            contagem(
                len(eliminados) - len(na_etapa), "pessoa foi eliminada,pessoas foram eliminadas"
            )
            + " em outra Etapa."
        )
    sem_resultado = len(restantes) - len(eliminados)
    if sem_resultado:
        motivos.append(
            contagem(sem_resultado, "pessoa sem resultado,pessoas sem resultado")
            + (f" em {etapa}." if etapa else ".")
        )
    return motivos, sem_resultado


def _saidas(sairam, contexto):
    """`{palavras: quantas}`, pelo desfecho em vigor de cada uma, e não deduzido.

    Quem desistiu do curso inteiro por outra lista não tem desfecho nesta (208).
    """
    desistiram = {chave(i) for i in contexto["desistentes"]}
    especies = {
        chave(chamada.inscricao_id): desfecho.especie
        for chamada in contexto["convocacoes"]
        if (desfecho := convocacao.desfecho_de(chamada)) is not None
    }
    return Counter(
        SAIDAS[da_convocacao.DESISTENCIA_EXPRESSA]
        if quem in desistiram
        else SAIDAS.get(especies.get(quem), DEIXOU)
        for quem in sairam
    )


# --- A situação e o que fazer ---------------------------------------------------------------------


def _situacao(linhas, totais, esperam, etapa, *, pode_agir, reserva):
    """`(frase, complementos)` do alto da tela."""
    com_quadro = [linha for linha in linhas if linha["estado"] != SEM_QUADRO]
    if not com_quadro:
        return "Este Edital não publicou vagas para esta classificação.", []
    if all(linha["ninguem_concorre"] for linha in com_quadro):
        return "Ninguém concorre pelas vagas desta classificação.", []
    velhas = _a_atualizar(linhas, esperam)
    if velhas:
        return _desatualizada(velhas, linhas, totais, pode_agir)
    ditas = _quem_espera(esperam, etapa) if esperam else _o_que_impede(linhas)
    vagas = contagem(totais["vagas"], "vaga,vagas")
    if not totais["vagas"]:
        do_cadastro = ["Quem for classificado fica no cadastro de reserva."] if reserva else []
        return "Esta classificação não tem vagas.", [*do_cadastro, *ditas]
    abertas = [
        linha
        for linha in com_quadro
        if linha["estado"] == SEM_DEFINICAO and not linha["ninguem_concorre"]
    ]
    if abertas:
        todas = len(abertas) == len(com_quadro)
        comeco = "Ainda não se sabe quem ocupa" if esperam else "Falta definir quem ocupa"
        quais = (
            _as(vagas, totais["vagas"])
            if todas
            else f"as vagas de: {_juntar([linha['rotulo'] for linha in abertas])}"
        )
        return f"{comeco} {quais}.", ditas
    if totais["ocupadas"] == totais["vagas"] > 1:
        return "Todas as vagas têm ocupante.", ditas
    frase = (
        f"{totais['ocupadas']} de {vagas} {'tem' if totais['ocupadas'] == 1 else 'têm'} ocupante."
    )
    if totais["a_ocupar"]:
        frase += " Falta 1." if totais["a_ocupar"] == 1 else f" Faltam {totais['a_ocupar']}."
    return frase, ditas


def _a_atualizar(linhas, esperam):
    """As listas desatualizadas; e as que a conta de hoje mudaria, quando ninguém falta avaliar:
    antes disso, atualizar seria refazer duas vezes."""
    return [
        linha
        for linha in linhas
        if linha["estado"] == DESATUALIZADA or (linha["atualizar"] and not esperam)
    ]


def _desatualizada(velhas, linhas, totais, pode_agir):
    complemento = []
    if len(velhas) == 1 and len(linhas) > 1:
        quem = "A ampla concorrência" if velhas[0]["lista_id"] is None else "A lista"
        complemento = [
            f"{quem} recebeu{motivo.removeprefix('Recebeu')}"
            if motivo.startswith("Recebeu")
            else motivo
            for motivo in velhas[0]["motivos"]
        ]
    impede = _o_que_impede(linhas)
    if impede:
        complemento += impede
    elif len(velhas) > 1:
        complemento += [
            f"{linha['rotulo']}: {dito[0].lower()}{dito[1:]}"
            for linha in velhas
            for dito in _ao_atualizar(linha)
        ]
    # Onde atualizar cede a vaga, ela não fica para ninguém desta lista preencher.
    cedem = any(linha["cederia"] for linha in velhas)
    if not impede and not cedem and totais["a_contar"] and pode_agir:
        complemento.append(
            "Atualize a ocupação para saber quem pode preenchê-"
            + ("la." if totais["a_contar"] == 1 else "las.")
        )
    if len(linhas) == 1:
        return "A ocupação das vagas precisa ser atualizada.", complemento
    if len(velhas) == 1:
        return f"A ocupação {_da_lista(velhas[0])} precisa ser atualizada.", complemento
    listas = _juntar([linha["rotulo"] for linha in velhas])
    return f"A ocupação precisa ser atualizada em: {listas}.", complemento


def _o_que_impede(linhas):
    """O impedimento por inteiro, uma vez. O da ampla vem primeiro, e é o que segura as reservadas:
    sem saber quem ocupa por ela, não se sabe quem sobra para a reserva."""
    impedidas = [linha for linha in linhas if linha["impedimento"]]
    if not impedidas:
        return []
    de_quem = f"{impedidas[0]['rotulo']}: " if len(linhas) > 1 else ""
    return [de_quem + impedidas[0]["impedimento"]]


def _quem_espera(esperam, etapa):
    pessoas = len(set().union(*esperam.values()))
    ditas = [
        contagem(pessoas, "pessoa que avançou ainda não tem,pessoas que avançaram ainda não têm")
        + f" resultado em {etapa[1]}."
    ]
    if sum(len(quem) for quem in esperam.values()) > pessoas:
        ditas.append(
            "As listas somam mais porque quem concorre pela reserva está também na ampla "
            "concorrência."
        )
    return ditas


def _acao(edital, marco, linhas, esperam, etapa, agora):
    """A ação principal, na ordem da FR-18208, ou `None` quando não há o que fazer."""
    vagas = agora.vagas if agora is not None else {}
    for linha in _a_atualizar(linhas, esperam):
        # A derivação pode mandar esperar antes de atualizar: a ação seria refazer duas vezes.
        situacao, _ = vagas.get(linha["lista_id"] or "", (a.OBSOLETO, None))
        espera = linha["estado"] == DESATUALIZADA and situacao != a.OBSOLETO
        if not espera and not linha["impedimento"]:
            # Direto à conferência da lista, que mostra quem ocuparia e pede o motivo.
            conferencia = reverse("interface:emitir-apuracao", args=[edital.id, marco["id"]])
            return Acao(
                f"Atualizar quem ocupa cada vaga{_onde(linha, linhas)}",
                conferencia + (f"?lista={linha['lista_id']}" if linha["lista_id"] else ""),
            )
    if esperam:
        return Acao(
            f"Abrir a Etapa {etapa[1]}",
            reverse("interface:distribuicao", args=[edital.id, etapa[0]]),
        )
    prontas = sum(vagas.get(linha["lista_id"] or "", ("",))[0] == a.PENDENTE for linha in linhas)
    if prontas:
        if any(linha["impedimento"] for linha in linhas):
            # O botão não resolve o que o impedimento segura, e não pode parecer que resolve.
            return Acao(
                "Conferir e definir "
                + ("a lista pronta" if prontas == 1 else f"as {prontas} listas prontas"),
                gesto=True,
            )
        return Acao("Conferir e definir quem ocupa cada vaga", gesto=True)
    if agora is None:
        return None
    if agora.acao is not None:
        return Acao(
            agora.acao.titulo,
            agora.acao.url or reverse("interface:marco", args=[edital.id, marco["id"]]),
            antes=PROXIMO,
        )
    for linha in linhas:
        # O que se resolve nesta mesma tela, no detalhe da lista, que abre sozinho (UX-6700).
        if linha["resolver"] or linha["pede_mais"]:
            que = "Resolver a vaga sem ocupante" if linha["resolver"] else "Pedir mais pessoas"
            return Acao(f"{que}{_onde(linha, linhas)}", f"#lista-{linha['numero']}", antes=PROXIMO)
    if agora.proximo is None:
        return None
    return Acao(agora.proximo.nome, agora.proximo.url, antes=PROXIMO)


def _da_para_definir_antes(linhas, agora):
    """Se o comando aceita definir agora o que convém esperar (FR-18209)."""
    from processo_seletivo.interface import conducao_do_marco

    return agora is not None and any(
        acao.operacao == conducao_do_marco.APURAR for acao in agora.outras
    )


# --- Texto ----------------------------------------------------------------------------------------


def _da_lista(linha):
    """ "da ampla concorrência", ou "da lista Pessoas com deficiência (PCD)": o nome publicado não
    concorda com o artigo."""
    return "da ampla concorrência" if linha["lista_id"] is None else f"da lista {linha['rotulo']}"


def _onde(linha, linhas):
    return "" if len(linhas) == 1 else f" {_da_lista(linha)}"


def _as(vagas, quantas):
    return "a vaga" if quantas == 1 else f"as {vagas}"


def _juntar(partes):
    return partes[0] if len(partes) == 1 else f"{', '.join(partes[:-1])} e {partes[-1]}"


__all__ = [
    "DEFINIDA",
    "DESATUALIZADA",
    "SEM_DEFINICAO",
    "SEM_A_REGRA",
    "SEM_QUADRO",
    "a_fila",
    "ler",
]
