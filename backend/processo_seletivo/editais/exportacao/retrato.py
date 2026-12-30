"""O retrato do rascunho importado, e o que mudou desde então (253, FR-15760 a FR-15763).

**A pergunta.** Depois de importar, a pessoa ajusta o Cronograma e, sem perceber, troca um critério
de desempate. Na Revisão, o GPS diz, parte por parte, o que continua como entrou e o que mudou.

**Sem guardar o conteúdo** (D-006, FR-15762). O registro da importação guarda um resumo por item:
o SHA-256 do item como ficou no rascunho ao fim da importação. Comparar é tirar o mesmo resumo do
rascunho de agora. Por isso a comparação diz **quantos** itens mudaram em cada parte, e não o valor
de antes — dizer o valor pediria guardá-lo, que é a segunda cópia da norma que o GPS não faz.

**Comparado com o rascunho importado, e não com o arquivo** (FR-15761). As identidades já são as
do destino, que as telas da composição preservam; e o que a importação não aplica — o contato, a
extração do sorteio, a situação dos Eventos — nunca aparece como alteração, porque nunca entrou no
retrato.
"""

import hashlib

from processo_seletivo.shared.canonical import canonical_bytes

# A extração é de cada certame: declará-la no destino é o esperado, e não mudança (FR-15761).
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


def _resumo(valor) -> str:
    # Dezesseis dígitos bastam para dizer "mudou": não é prova, é comparação, e o registro guarda
    # um por item.
    return hashlib.sha256(canonical_bytes(valor)).hexdigest()[:16]


def _sem(objeto, chaves):
    return {chave: valor for chave, valor in objeto.items() if chave not in chaves}


def _metodo(metodo):
    return _sem(metodo, CAMPOS_DA_EXTRACAO) if isinstance(metodo, dict) else metodo


def itens(conteudo) -> dict:
    """`{parte: {identidade: item}}` — o que se compara, já sem o que não é comparável."""
    partes = {chave: {} for chave, *_ in PARTES}
    for perfil in conteudo.get("profiles") or []:
        pid = str(perfil.get("id"))
        partes["perfis"][pid] = _sem(perfil, FORA_DO_PERFIL)
        partes["vagas"][f"{pid}:vagas"] = {chave: perfil.get(chave) for chave in VAGAS_DO_PERFIL}
        for modalidade in perfil.get("competitionModalities") or []:
            partes["vagas"][str(modalidade.get("id"))] = modalidade
        for linha in perfil.get("vacancyTable") or []:
            partes["vagas"][str(linha.get("id"))] = linha
        for marco in perfil.get("classificationMilestones") or []:
            partes["classificacao"][str(marco.get("id"))] = {
                **marco,
                "drawMethod": _metodo(marco.get("drawMethod")),
            }
    if conteudo.get("drawMethod"):
        partes["classificacao"]["metodo-comum"] = _metodo(conteudo["drawMethod"])
    for evento in conteudo.get("schedule") or []:
        partes["cronograma"][str(evento.get("id"))] = _sem(evento, ("status",))
    for etapa in conteudo.get("stages") or []:
        partes["etapas"][str(etapa.get("id"))] = _sem(etapa, ("criteria",))
        for criterio in etapa.get("criteria") or []:
            partes["barema"][str(criterio.get("id"))] = criterio
    for documento in conteudo.get("documentRequirements") or []:
        partes["documentos"][str(documento.get("id"))] = documento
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
        partes["inscricao"][str(grupo.get("id"))] = grupo
    for anexo in conteudo.get("attachments") or []:
        # Pelos bytes, e não pelo registro: substituir o arquivo por outro igual não é mudança.
        partes["anexos"][str(anexo.get("id"))] = {
            "rotulo": anexo.get("label"),
            "ordem": anexo.get("order"),
            "bytes": anexo.get("artifactHash"),
        }
    for secao in conteudo.get("sections") or []:
        texto = secao.get("content")
        if secao.get("type") != "GENERATED" and texto:
            partes["texto"][str(secao.get("key"))] = texto
    return partes


def tirar(conteudo) -> dict:
    """O retrato: `{parte: {identidade: resumo}}`. É o que vai ao registro da importação."""
    return {
        parte: {identidade: _resumo(item) for identidade, item in dos_itens.items()}
        for parte, dos_itens in itens(conteudo).items()
    }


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
