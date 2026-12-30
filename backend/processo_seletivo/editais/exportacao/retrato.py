"""O retrato do rascunho importado, e o que mudou desde então (255, FR-15960 a FR-15963).

**A pergunta.** Depois de importar, a pessoa ajusta o Cronograma e, sem perceber, troca um critério
de desempate. Na Revisão, o GPS diz, parte por parte, o que continua como entrou e o que mudou.

**Sem guardar o conteúdo** (D-006, FR-15962). O registro da importação guarda um resumo por item:
o SHA-256 do item como ficou no rascunho ao fim da importação. Comparar é tirar o mesmo resumo do
rascunho de agora. Por isso a comparação diz **quantos** itens mudaram em cada parte, e não o valor
de antes — dizer o valor pediria guardá-lo, que é a segunda cópia da norma que o GPS não faz.

**O número de ordem não é o item.** As telas renumeram ao gravar, e retirar um item renumera os
seguintes. O resumo do item não leva o `order`; a ordem dos itens entre si se compara à parte, e
aparece como "ordem alterada".

**Comparado com o rascunho importado, e não com o arquivo** (FR-15961). As identidades já são as
do destino, que as telas da composição preservam; e o que a importação não aplica — o contato, a
extração do sorteio, a situação dos Eventos — nunca aparece como alteração, porque nunca entrou no
retrato.
"""

import hashlib

from processo_seletivo.shared.canonical import canonical_bytes

# A extração é de cada certame: declará-la no destino é o esperado, e não mudança (FR-15961).
CAMPOS_DA_EXTRACAO = ("occurrence", "occurrenceAt")
# O que do Perfil é contado em outra parte, ou não é configuração que alguém compõe.
FORA_DO_PERFIL = (
    "competitionModalities",
    "vacancyTable",
    "classificationMilestones",
    "immediateVacancies",
    "reserveType",
    "reserveLimit",
    "vacancyReversion",
    "convocationSequence",
    "classificationInformation",
    "callInformation",
)
VAGAS_DO_PERFIL = (
    "immediateVacancies",
    "reserveType",
    "vacancyReversion",
    "convocationSequence",
    "generalCompetitionModalityId",
)

PARTES = (
    ("perfis", "Perfis de Vaga", "Perfil", "Perfis"),
    ("vagas", "Vagas e reservas", "item", "itens"),
    ("cronograma", "Cronograma", "Evento", "Eventos"),
    ("etapas", "Etapas de Avaliação", "Etapa", "Etapas"),
    ("barema", "Barema", "critério", "critérios"),
    ("classificacao", "Classificação", "item", "itens"),
    ("documentos", "Documentos exigidos", "documento", "documentos"),
    ("inscricao", "Inscrição e validade", "item", "itens"),
    ("anexos", "Anexos", "anexo", "anexos"),
    ("texto", "Texto das seções", "seção", "seções"),
)
ROTULO = {chave: rotulo for chave, rotulo, _, _ in PARTES}
# As partes em que a ordem dos itens é decisão de quem compõe, e a chave do retrato que a guarda.
PARTES_COM_ORDEM = ("cronograma", "etapas", "barema", "classificacao", "documentos", "anexos")
ORDEM = "ordem"


def _resumo(valor) -> str:
    # Dezesseis dígitos bastam para dizer "mudou": não é prova, é comparação, e o registro guarda
    # um por item.
    return hashlib.sha256(canonical_bytes(valor)).hexdigest()[:16]


def _sem(objeto, chaves):
    return {chave: valor for chave, valor in objeto.items() if chave not in chaves}


def _metodo(metodo):
    return _sem(metodo, CAMPOS_DA_EXTRACAO) if isinstance(metodo, dict) else metodo


def _pela_posicao(valor):
    """O mesmo valor, com o `order` de cada lista trocado pela posição que ele dá ao item.

    **A gravação de uma etapa renumera, e renumerar não é mudar.** A etapa Inscrição grava os
    documentos de 1 a N; o Edital importado de um modelo trazia 7, 8, 9, 12. Comparando o número,
    salvar a etapa sem tocar em nada aparecia como sete documentos alterados — achado da revisão de
    código, com teste. Vale para as listas **de dentro** de um item — os critérios de desempate de
    um marco, por exemplo —, em que trocar dois de lugar é mudar o item. A ordem dos itens entre
    si é comparada à parte, em `_ler`.
    """
    if isinstance(valor, dict):
        return {chave: _pela_posicao(item) for chave, item in valor.items()}
    if not isinstance(valor, list):
        return valor
    lista = [_pela_posicao(item) for item in valor]
    numerados = [
        (item.get("order"), indice)
        for indice, item in enumerate(lista)
        if isinstance(item, dict) and isinstance(item.get("order"), int)
    ]
    if len(numerados) != len(lista) or not lista:
        return lista
    posicao = {indice: lugar for lugar, (_, indice) in enumerate(sorted(numerados), start=1)}
    return [{**item, "order": posicao[indice]} for indice, item in enumerate(lista)]


def _em_ordem(lista):
    """Os itens na ordem que o `order` deles dá; se algum não o tem, como vieram."""
    lista = list(lista or [])
    if all(isinstance(item.get("order"), int) for item in lista):
        return sorted(lista, key=lambda item: item["order"])
    return lista


def _ler(conteudo):
    """`(partes, sequencias)`: o que se compara de cada item, e a ordem dos itens entre si.

    **O `order` não entra no resumo do item** (achado da revisão de código). Retirar o segundo de
    sete documentos renumera os cinco seguintes, e com o número — ou a posição — no resumo a
    Revisão dizia "5 documentos alterados, 1 retirado": quem conferia procurava cinco alterações
    que não fez. A ordem é outra pergunta, respondida pela sequência das identidades que continuam
    na lista, dentro do grupo em que a ordem vale — os critérios de uma Etapa, os marcos de um
    Perfil.
    """
    conteudo = _pela_posicao(conteudo)
    partes = {chave: {} for chave, *_ in PARTES}
    sequencias = {chave: {} for chave in PARTES_COM_ORDEM}

    def guardar(parte, identidade, item, grupo=""):
        identidade = str(identidade)
        partes[parte][identidade] = _sem(item, ("order",)) if isinstance(item, dict) else item
        if parte in sequencias:
            sequencias[parte].setdefault(str(grupo), []).append(identidade)

    for perfil in conteudo.get("profiles") or []:
        pid = str(perfil.get("id"))
        guardar("perfis", pid, _sem(perfil, FORA_DO_PERFIL))
        guardar("vagas", f"{pid}:vagas", {chave: perfil.get(chave) for chave in VAGAS_DO_PERFIL})
        for modalidade in perfil.get("competitionModalities") or []:
            guardar("vagas", modalidade.get("id"), modalidade)
        for linha in perfil.get("vacancyTable") or []:
            guardar("vagas", linha.get("id"), linha)
        for marco in _em_ordem(perfil.get("classificationMilestones")):
            guardar(
                "classificacao",
                marco.get("id"),
                {**marco, "drawMethod": _metodo(marco.get("drawMethod"))},
                grupo=pid,
            )
    if conteudo.get("drawMethod"):
        partes["classificacao"]["metodo-comum"] = _metodo(conteudo["drawMethod"])
    for evento in _em_ordem(conteudo.get("schedule")):
        guardar("cronograma", evento.get("id"), _sem(evento, ("status",)))
    for etapa in _em_ordem(conteudo.get("stages")):
        guardar("etapas", etapa.get("id"), _sem(etapa, ("criteria",)))
        for criterio in _em_ordem(etapa.get("criteria")):
            guardar("barema", criterio.get("id"), criterio, grupo=etapa.get("id"))
    for documento in _em_ordem(conteudo.get("documentRequirements")):
        guardar("documentos", documento.get("id"), documento)
    for chave in (
        "maxInscricoesPorCandidato",
        "matriculationRequest",
        "requestsResidenceMunicipality",
        "validity",
        "callVenue",
        "callVenueAddress",
    ):
        if conteudo.get(chave) not in (None, "", False, {}):
            partes["inscricao"][chave] = conteudo[chave]
    for grupo in conteudo.get("priorityGroups") or []:
        guardar("inscricao", grupo.get("id"), grupo)
    for anexo in _em_ordem(conteudo.get("attachments")):
        # Pelos bytes, e não pelo registro: substituir o arquivo por outro igual não é mudança.
        guardar(
            "anexos",
            anexo.get("id"),
            {"rotulo": anexo.get("label"), "bytes": anexo.get("artifactHash")},
        )
    for secao in conteudo.get("sections") or []:
        texto = secao.get("content")
        if secao.get("type") != "GENERATED" and texto:
            partes["texto"][str(secao.get("key"))] = texto
    return partes, sequencias


def itens(conteudo) -> dict:
    """`{parte: {identidade: item}}` — o que se compara, já sem o que não é comparável."""
    return _ler(conteudo)[0]


def tirar(conteudo) -> dict:
    """O retrato: `{parte: {identidade: resumo}}`, e a ordem. Vai ao registro da importação."""
    partes, sequencias = _ler(conteudo)
    return {
        **{
            parte: {identidade: _resumo(item) for identidade, item in dos_itens.items()}
            for parte, dos_itens in partes.items()
        },
        ORDEM: sequencias,
    }


def _reordenado(antes, agora) -> bool:
    """Os itens que continuam no grupo estão em outra ordem? Os dois são `{grupo: [ids]}`."""
    if not isinstance(antes, dict):
        return False
    for grupo, sequencia in antes.items():
        de_agora = agora.get(grupo)
        if not isinstance(sequencia, list) or de_agora is None:
            continue
        ficaram = [identidade for identidade in sequencia if identidade in de_agora]
        if ficaram != [identidade for identidade in de_agora if identidade in sequencia]:
            return True
    return False


def _contagem(n, singular, plural):
    return f"{n} {singular if n == 1 else plural}"


def comparar(retrato, conteudo) -> list:
    """Uma linha por parte: se está como entrou, ou quantos itens mudaram, saíram ou entraram.

    Parte que o retrato não tem — registro de uma versão anterior deste módulo — fica de fora: não
    se afirma "preservado" sobre o que não foi fotografado.
    """
    agora = tirar(conteudo)
    linhas = []
    for parte, rotulo, singular, plural in PARTES:
        antes = retrato.get(parte) if isinstance(retrato, dict) else None
        if not isinstance(antes, dict):
            continue
        depois = agora[parte]
        alterados = sum(1 for chave, resumo in antes.items() if depois.get(chave, resumo) != resumo)
        removidos = sum(1 for chave in antes if chave not in depois)
        acrescentados = sum(1 for chave in depois if chave not in antes)
        ordem_de_antes = retrato.get(ORDEM) if isinstance(retrato.get(ORDEM), dict) else {}
        reordenado = _reordenado(ordem_de_antes.get(parte), agora[ORDEM].get(parte) or {})
        pedacos = []
        if alterados:
            pedacos.append(
                f"{_contagem(alterados, singular, plural)} "
                f"{'alterado' if alterados == 1 else 'alterados'}"
            )
        if removidos:
            pedacos.append(
                f"{_contagem(removidos, singular, plural)} "
                f"{'retirado' if removidos == 1 else 'retirados'}"
            )
        if acrescentados:
            pedacos.append(
                f"{_contagem(acrescentados, singular, plural)} "
                f"{'acrescentado' if acrescentados == 1 else 'acrescentados'}"
            )
        if reordenado:
            pedacos.append("ordem alterada")
        linhas.append(
            {
                "parte": parte,
                "rotulo": rotulo,
                "total": len(antes),
                "preservado": not pedacos,
                "frase": ", ".join(pedacos) if pedacos else "Como foi importado",
            }
        )
    return linhas
