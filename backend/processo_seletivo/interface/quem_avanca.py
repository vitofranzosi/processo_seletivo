"""Quem avança, e de onde vem esse número: a frase, o limite e as pessoas (273, FR-17720).

**Nada aqui decide quem avança.** A proposta é a de `calcular_corte`, a mesma que a assinatura cobre
e que o comando recalcula; este módulo soma as parcelas dela numa frase, põe a marca nas pessoas da
classificação emitida e mostra à parte quem está no limite.

**As pessoas vêm do ato, e não de um cálculo novo**: é da classificação emitida que a definição sai,
e um caminho só serve à ordem calculada e à sorteada, que não tem nota.

**Com Etapa seguinte, avançar; sem ela, poder ser convocado** (D-002). As palavras são as de
`porque_da_ordem`, para que a classificação e esta tela não divirjam.
"""

from django.core import signing

from processo_seletivo.classificacao.application import explicacao as explicacao_da_ordem
from processo_seletivo.classificacao.domain import faixa
from processo_seletivo.classificacao.domain.nomes import nomes_do_marco
from processo_seletivo.classificacao.models import ItemDoCorte, PosicaoNaOrdem
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import conteudo_da_conferencia, porque_da_ordem
from processo_seletivo.interface.templatetags.interface_extras import contagem

PROGREDIU = ItemDoCorte.Consequencia.PROGREDIU
#: Quantas pessoas de cada lado do limite a tela mostra à parte.
DE_CADA_LADO = 3


def palavras_da_regra(regra):
    return porque_da_ordem.AVANCAR if faixa.etapa_governada(regra) else porque_da_ordem.CONVOCAR


# --- A frase --------------------------------------------------------------------------------------


def _juntar(partes):
    return partes[0] if len(partes) == 1 else f"{', '.join(partes[:-1])} e {partes[-1]}"


def _do_edital(regra, alvo, suplentes):
    """`["as 20 vagas da lista", "10 suplentes"]` — o que o Edital manda, sem a parcela zerada."""
    partes = []
    if alvo and regra["targetKind"] == faixa.ALVO_DO_QUADRO:
        partes.append("a única vaga da lista" if alvo == 1 else f"as {alvo} vagas da lista")
    elif alvo:
        partes.append(f"{alvo} pelo número fixo do Edital")
    if suplentes:
        partes.append(contagem(suplentes, "suplente,suplentes"))
    return partes


def frase(proposta):
    """Quantas pessoas avançam e de onde vem o número, com uma soma que fecha (FR-17720)."""
    regra, itens = proposta["regra"], proposta["itens"]
    avanca = palavras_da_regra(regra)
    alvo, suplentes = int(proposta["alvo"] or 0), proposta["excedente"]
    com_posicao = sum(1 for item in itens if item["posicao"] is not None)
    quantas = proposta["progrediram"]
    do_edital = _do_edital(regra, alvo, suplentes)
    if not com_posicao:
        return f"{avanca['ninguem']}: esta lista não tem ninguém com posição."
    if not quantas:
        return f"{avanca['ninguem']}: o Edital não prevê vaga nem suplente nesta lista."
    verbo = avanca["verbo_um"] if quantas == 1 else avanca["verbo"]
    if quantas == com_posicao:
        todas = (
            "a única pessoa" if quantas == 1 else f"todas as {quantas} pessoas"
        ) + " com posição"
        limite = alvo + suplentes
        if limite == quantas:
            return f"{verbo} {todas}: {_juntar(do_edital)}."
        if limite > quantas:
            return f"{verbo} {todas}. O Edital permite até {limite}: {_juntar(do_edital)}."
    partes = list(do_edital)
    pelo_empate = sum(1 for item in itens if item["excedente_por_empate"])
    if pelo_empate:
        partes.append(f"{pelo_empate} a mais pelo empate no {proposta['ultima_posicao']}º lugar")
    return f"{verbo} {contagem(quantas, 'pessoa,pessoas')}: {_juntar(partes)}."


def _como_se_chegou(definicao, itens):
    """Como a definição chegou ao número, do que ela gravou, ou vazio quando ela não o diz.

    A conta é a de `frase`, sobre a regra, o número e os suplentes que o ato guardou: a norma de
    hoje pode ter mudado, e a explicação é a de quando se definiu.
    """
    universo = definicao.universo or {}
    alvo = (universo.get("target") or {}).get("count")
    regra = universo.get("cutRule") or {}
    if alvo is None or "surplus" not in universo or not regra.get("targetKind"):
        return ""
    limite = int(alvo) + int(universo["surplus"] or 0)
    partes = _do_edital(regra, int(alvo), int(universo["surplus"] or 0))
    dela = [item for item in itens if item["corte_id"] == definicao.id]
    if len(dela) < limite:
        # Só fica abaixo do número quem esgotou a lista: o empate que impedia teria sido recusado.
        # Com data, porque a lista pode ter sido classificada de novo depois.
        quem = "a única pessoa" if len(dela) == 1 else "todas as pessoas"
        return (
            f"{quem} com posição quando se definiu. O Edital permitia até {limite}: "
            f"{_juntar(partes)}"
        )
    pelo_empate = sum(1 for item in dela if item["excedente_por_empate"])
    if pelo_empate:
        partes.append(f"{pelo_empate} a mais pelo empate no {definicao.ultima_posicao}º lugar")
    return _juntar(partes)


def frase_da_definicao(geracao, itens_por_faixa, itens):
    """O que está definido hoje, como se chegou ao número, e as chamadas depois dela."""
    avanca = palavras_da_regra((geracao[0].universo or {}).get("cutRule"))
    parcelas = [itens_por_faixa.get(item.id, 0) for item in geracao]
    total = sum(parcelas)
    if not total:
        return f"{avanca['ninguem']}."
    verbo = avanca["verbo_um"] if total == 1 else avanca["verbo"]
    ultima = max(item.ultima_posicao or 0 for item in geracao)
    inicio = f"{verbo} {contagem(total, 'pessoa,pessoas')}, até o {ultima}º lugar"
    como = _como_se_chegou(geracao[0], itens)
    if len(geracao) == 1:
        return f"{inicio}: {como}." if como else f"{inicio}."
    depois = contagem(total - parcelas[0], "chamada depois,chamadas depois")
    na_definicao = f"{parcelas[0]} na definição" + (f" ({como})" if como else "")
    return f"{inicio}: {na_definicao} e {depois}."


def frase_da_chamada(proposta, pedidas):
    """Chamar mais gente: quantas a mais, de que lugar a que lugar (FR-17724)."""
    dentro = [item for item in proposta["itens"] if item["consequencia"] == PROGREDIU]
    if not dentro:
        return "Ninguém mais: não há pessoa com posição depois do limite atual."
    primeira, ultima = proposta["primeira_posicao"], proposta["ultima_posicao"]
    lugares = f"no {ultima}º lugar" if primeira == ultima else f"do {primeira}º ao {ultima}º lugar"
    texto = f"{contagem(len(dentro), 'pessoa a mais,pessoas a mais')}, {lugares}."
    if len(dentro) < pedidas:
        texto += f" Você pediu {pedidas}, e a lista acaba antes."
    elif len(dentro) > pedidas:
        texto += f" Você pediu {pedidas}, e o Edital leva junto quem empatou no último lugar."
    return texto


# --- As pessoas -----------------------------------------------------------------------------------


def linhas_do_ato(ato, apenas=None):
    """`(linhas, marco)` da classificação, com nome, protocolo e modalidade. `apenas` a estreita."""
    conteudo = ato.versao.content
    nomes = nomes_do_marco(conteudo, perfil_id=ato.perfil_id, marco_id=ato.marco_id)
    grupos = grupos_de_prioridade.por_id(conteudo)
    posicoes = PosicaoNaOrdem.objects.filter(ato=ato)
    if apenas is not None:
        posicoes = posicoes.filter(inscricao_id__in=apenas)
    return [
        {
            "inscricao_id": str(linha["inscricao_id"]),
            "nome": linha["inscricao__nome"],
            "protocolo": linha["inscricao__protocolo"],
            "posicao": linha["posicao"],
            "pontuacao": linha["pontuacao_combinada"],
            "modalidade_id": linha["modalidade_id"],
            "modalidade": nomes["modalidades"].get(str(linha["modalidade_id"]), ""),
            "grupo": (grupos.get(str(linha["grupo_id"])) or {}).get("name", ""),
            "empate_residual": linha["empate_residual"],
            "consequencia": linha["consequencia"],
            "motivo": linha["motivo"],
        }
        for linha in posicoes.order_by("posicao", "inscricao__protocolo", "inscricao_id").values(
            "inscricao_id",
            "inscricao__nome",
            "inscricao__protocolo",
            "posicao",
            "pontuacao_combinada",
            "modalidade_id",
            "grupo_id",
            "empate_residual",
            "consequencia",
            "motivo",
        )
    ], nomes["marco"]


def pessoas(ato, dentro, *, campo, marca="", sobre=None, outra_lista=None):
    """As pessoas da classificação, com a linha de quem avança e quem está no limite.

    `dentro` são as inscrições que avançam; `sobre`, o que dizer de quem entrou por outra razão que
    não a posição; `outra_lista`, por onde segue quem não avança por esta.
    """
    sobre, outra_lista = sobre or {}, outra_lista or {}
    linhas, marco = linhas_do_ato(ato)
    conteudo = ato.versao.content
    do_sorteio = (ato.universo or {}).get("origem") == explicacao_da_ordem.ORIGEM_SORTEIO
    explicada = None if do_sorteio else explicacao_da_ordem.do_ato(ato)
    textos = porque_da_ordem.textos_dos_criterios(
        conteudo, perfil_id=ato.perfil_id, marco_id=ato.marco_id
    )
    com_posicao = [linha for linha in linhas if linha["posicao"] is not None]
    nomes = {linha["inscricao_id"]: linha["nome"] for linha in linhas}
    motivos = (
        porque_da_ordem.porques(explicada, explicada["linhas"], textos, nomes, conteudo)
        if explicada is not None
        else None
    )
    ultimo = max((i for i, x in enumerate(com_posicao) if x["inscricao_id"] in dentro), default=-1)
    for indice, linha in enumerate(com_posicao):
        chave = linha["inscricao_id"]
        linha["porque"] = (motivos or {}).get(chave)
        linha["dentro"] = chave in dentro
        linha["fecha_a_faixa"] = indice == ultimo and indice + 1 < len(com_posicao)
        linha["sobre"] = sobre.get(chave, "") or (
            # Quem entrou por uma chamada já avança por esta: dizer a outra lista o poria nas duas.
            f"segue pela lista {outra_lista[chave]}"
            if chave not in dentro and outra_lista.get(chave)
            else ""
        )
    sem_posicao = [linha for linha in linhas if linha["posicao"] is None]
    for linha in sem_posicao:
        if outra_lista.get(linha["inscricao_id"]):
            linha["sobre"] = f"segue pela lista {outra_lista[linha['inscricao_id']]}"
    de_fora = conteudo_da_conferencia.sem_posicao_por_motivo(sem_posicao)
    tem_grupos = grupos_de_prioridade.prioriza(marco)
    return {
        "campo": campo,
        "sufixo": f"{campo}-",
        "posicoes": com_posicao,
        "explicada": explicada is not None,
        # A falta de explicação só é defeito na ordem calculada: a do sorteio não tem nota.
        "sem_explicacao": explicada is None and not do_sorteio,
        "do_sorteio": do_sorteio,
        "tem_grupos": tem_grupos,
        "colunas": 4 + (explicada is not None) + tem_grupos - do_sorteio,
        "marca_da_faixa": marca,
        "limite": com_posicao[ultimo]["posicao"] if 0 <= ultimo < len(com_posicao) - 1 else None,
        "no_limite": _no_limite(com_posicao, ultimo),
        "o_que_separou": _o_que_separou(com_posicao, ultimo, explicada, textos, nomes, do_sorteio),
        "de_fora": de_fora,
        "quantas_de_fora": len(sem_posicao),
        "vazia": "",
        "tamanho": len(linhas),
        "conta": len(com_posicao) > conteudo_da_conferencia.CONTA,
        "rola": len(com_posicao) > conteudo_da_conferencia.ROLA,
    }


def _no_limite(linhas, ultimo):
    """As últimas que avançam e as primeiras que não, ou vazio sem limite a mostrar (FR-17721)."""
    if ultimo < 0 or ultimo + 1 >= len(linhas):
        return []
    return linhas[max(0, ultimo + 1 - DE_CADA_LADO) : ultimo + 1 + DE_CADA_LADO]


def _o_que_separou(linhas, ultimo, explicada, textos, nomes, do_sorteio):
    """Por que a última entrou e a seguinte não: o grupo, a nota ou o critério do desempate."""
    if ultimo < 0 or ultimo + 1 >= len(linhas):
        return ""
    dentro, fora = linhas[ultimo], linhas[ultimo + 1]
    if do_sorteio:
        return "A ordem entre as duas é a do sorteio."
    if dentro["grupo"] != fora["grupo"]:
        return (
            f"{fora['nome']} está em “{fora['grupo']}”, que o Edital chama depois."
            if fora["grupo"]
            else f"{fora['nome']} não está em grupo de prioridade, e o Edital chama depois."
        )
    if explicada is None:
        return ""
    if dentro["pontuacao"] != fora["pontuacao"]:
        nota = porque_da_ordem.escrever_valor
        return (
            f"A nota separou as duas: {nota(dentro['pontuacao'])}, contra "
            f"{nota(fora['pontuacao'])}."
        )
    no_lugar = sum(linha["posicao"] == dentro["posicao"] for linha in linhas)
    return porque_da_ordem.no_desempate(
        explicada,
        textos,
        nomes,
        fora["inscricao_id"],
        # Com várias no último lugar, nomear uma só apontaria alguém ao acaso.
        quem=f"Quem está no {dentro['posicao']}º lugar" if no_lugar > 1 else "",
    )


# --- O que mudou ----------------------------------------------------------------------------------

SAL = "quem-avanca-lido"
#: Quantas pessoas a mudança nomeia de cada lado; as outras são uma contagem.
NOMEADAS = 10


def _dentro(proposta):
    return [i["inscricao_id"] for i in proposta["itens"] if i["consequencia"] == PROGREDIU]


def retrato(proposta, geracao):
    """O que a página mostrou, para o envio recusado dizer o que mudou desde então (FR-17723)."""
    return signing.dumps(
        {
            "ato": str(proposta["ato"].id),
            "definicao": [str(item.id) for item in geracao],
            "dentro": [str(item) for item in _dentro(proposta)],
        },
        salt=SAL,
        compress=True,
    )


def desde_a_leitura(edital, lido, proposta, geracao):
    """`{definicao, **mudou}` entre a página que a pessoa leu e a de agora, ou `None`.

    `definicao` diz se a definição em vigor mudou no meio: a `primeira`, que não existia, a
    `refeita` ou a `chamada` de mais pessoas.
    """
    try:
        antes = signing.loads(lido or "", salt=SAL)
    except signing.BadSignature:
        return None
    agora = [str(item.id) for item in geracao]
    definicao = ""
    if agora != antes["definicao"]:
        lida = antes["definicao"]
        if not lida:
            definicao = "primeira"
        else:
            definicao = "chamada" if agora[: len(lida)] == lida else "refeita"
    return {
        "definicao": definicao,
        "classificacao": antes["ato"] != str(proposta["ato"].id) if proposta else False,
        **mudou(edital, antes["dentro"], _dentro(proposta) if proposta else antes["dentro"]),
    }


def ao_refazer(edital, geracao, proposta):
    """Quem passa a entrar e quem deixa, se o que está definido hoje for refeito agora."""
    itens, _ = _itens_da_definicao(geracao)
    return mudou(edital, [item["inscricao_id"] for item in itens], _dentro(proposta))


def mudou(edital, antes, agora):
    """`{entram, saem}`, cada um com as pessoas nomeadas e quantas ficaram sem nome."""
    antes, agora = {str(item) for item in antes}, {str(item) for item in agora}
    pessoas = {
        str(chave): {"nome": nome, "protocolo": protocolo}
        for chave, nome, protocolo in Inscricao.objects.filter(edital=edital, id__in=antes ^ agora)
        .order_by("protocolo")
        .values_list("id", "nome", "protocolo")
    }

    def lado(de):
        ditas = [pessoa for chave, pessoa in pessoas.items() if chave in de]
        return {"pessoas": ditas[:NOMEADAS], "outras": max(0, len(ditas) - NOMEADAS)}

    return {"entram": lado(agora - antes), "saem": lado(antes - agora), "alguem": antes != agora}


# --- As telas -------------------------------------------------------------------------------------


def da_proposta(proposta, *, campo, outra_lista=None):
    """O que se define agora: a frase, as pessoas e o limite, da proposta que a assinatura cobre."""
    dentro = {
        item["inscricao_id"] for item in proposta["itens"] if item["consequencia"] == PROGREDIU
    }
    palavras = palavras_da_regra(proposta["regra"])
    return {
        **pessoas(
            proposta["ato"],
            dentro,
            campo=campo,
            marca=f"{palavras['definida']}. {palavras['nao_e_vaga']}",
            sobre=_sobre(proposta["itens"]),
            outra_lista=outra_lista,
        ),
        "frase": frase(proposta),
        "quantas": proposta["progrediram"],
    }


def das_listas(itens):
    """O conteúdo da conferência de todas as listas (FR-17725), na ordem do alcance."""
    listas = conteudo_da_conferencia.abrir(
        [
            {**da_proposta(item["proposta"], campo=item["campo"]), "rotulo": item["rotulo"]}
            for item in itens
        ]
    )
    return {
        "listas": listas,
        "explicadas": any(lista["explicada"] for lista in listas),
        "alguem": any(lista["quantas"] for lista in listas),
    }


def _itens_da_definicao(geracao):
    """`(quem avança, quantas por chamada)` de tudo o que está definido nesta lista."""
    itens, por_chamada = [], {}
    for item in ItemDoCorte.objects.filter(
        corte_id__in=[item.id for item in geracao], consequencia=PROGREDIU
    ).values(
        "corte_id", "inscricao_id", "posicao", "consequencia", "excedente_por_empate", "motivo"
    ):
        itens.append({**item, "inscricao_id": str(item["inscricao_id"])})
        por_chamada[item["corte_id"]] = por_chamada.get(item["corte_id"], 0) + 1
    return itens, por_chamada


def frase_de_hoje(geracao):
    """O que está definido, sem as pessoas: para a tela que já mostra como ficaria ao refazer."""
    itens, por_chamada = _itens_da_definicao(geracao)
    return frase_da_definicao(geracao, por_chamada, itens)


def da_chamada(proposta, *, campo):
    """Só quem seria chamado a mais, sem o porquê: a razão de cada um está na página da lista."""
    lista = da_proposta(proposta, campo=campo)
    lista["posicoes"] = [
        {**linha, "porque": None, "fecha_a_faixa": False}
        for linha in lista["posicoes"]
        if linha["dentro"]
    ]
    lista["colunas"] -= lista["explicada"]
    return lista


def da_definicao(geracao, *, campo, outra_lista=None):
    """O que está definido, com as chamadas que vieram depois, sobre o ato que elas leram."""
    itens, por_chamada = _itens_da_definicao(geracao)
    palavras = palavras_da_regra((geracao[0].universo or {}).get("cutRule"))
    return {
        **pessoas(
            geracao[0].ato,
            {item["inscricao_id"] for item in itens},
            campo=campo,
            marca=f"{palavras['definida']}. {palavras['nao_e_vaga']}",
            sobre=_sobre(itens),
            outra_lista=outra_lista,
        ),
        "frase": frase_da_definicao(geracao, por_chamada, itens),
        "quantas": len(itens),
    }


def _sobre(itens):
    """Quem entrou por outra razão que não só a posição: o empate no limite, ou o grupo.

    **O empate é de todos os que dividem o último lugar**, e não só dos que o passaram do número do
    Edital: qual deles "sobrou" depende da ordem de leitura, e a tela diria coisas diferentes de
    pessoas iguais.
    """
    # Com chamadas depois, o último lugar andou: o empate da primeira definição já não é no limite.
    ultimo = max((i["posicao"] for i in itens if i["consequencia"] == PROGREDIU), default=None)
    no_empate = {
        item["posicao"]
        for item in itens
        if item["excedente_por_empate"] and item["posicao"] == ultimo
    }
    saida = {}
    for item in itens:
        if item["consequencia"] != PROGREDIU:
            continue
        partes = ["empatada no último lugar"] if item["posicao"] in no_empate else []
        if item["motivo"]:
            partes.append(item["motivo"])
        if partes:
            saida[item["inscricao_id"]] = "; ".join(partes)
    return saida


__all__ = [
    "ao_refazer",
    "da_chamada",
    "da_definicao",
    "da_proposta",
    "das_listas",
    "desde_a_leitura",
    "frase",
    "frase_da_chamada",
    "frase_da_definicao",
    "frase_de_hoje",
    "linhas_do_ato",
    "mudou",
    "palavras_da_regra",
    "retrato",
]
