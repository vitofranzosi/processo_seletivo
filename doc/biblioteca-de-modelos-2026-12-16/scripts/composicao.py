"""O que o arquivo não traz, composto como a tela compõe: Classificação, convocação e efeitos.

A importação (183) entrega Perfis, Modalidades, quadro, cronograma, Etapas, barema, documentos e
seções. **Fora do escopo dela, por decisão**, ficam o marco classificatório, o método do sorteio, o
corte, o desempate, a forma de convocação, a reversão de vagas, a sequência de convocação e os
efeitos das Etapas restritas. São as "pendências fora do escopo" que a extração registra para a
pessoa configurar — e é o que este módulo faz, sobre o rascunho já importado, gravando pela mesma
porta (`replace_draft`).

**Cada função recebe o rascunho na forma da tela e o devolve completo.** `ctx.id(ref)` traduz a
referência do arquivo para a identidade que a importação gerou; nada aqui escreve identidade de
outro Edital.

**Cada decisão tomada aqui está no catálogo** (`catalogo.py`, `decisoes_de_composicao`), com a
cláusula do edital que a sustenta ou a marca de que é interpretação. Um valor que nenhuma cláusula
sustenta não entra: o modelo fica com a pendência, e o catálogo a explica.
"""

import uuid
from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

ZONA = ZoneInfo("America/Sao_Paulo")
ARREDONDAMENTO = {"scale": 2, "mode": "MEIO_PARA_CIMA"}


class Contexto:
    """As identidades do rascunho importado, pelas referências do arquivo."""

    def __init__(self, mapa, concurso_para):
        self.mapa = mapa
        self.concurso_para = concurso_para

    def id(self, ref):
        return self.mapa[ref]


def nova():
    return str(uuid.uuid4())


def corte(*, alvo, excedente=0, governa="NONE", continua=True, empate="STRICT"):
    """A regra de corte. `alvo` é um número (alvo fixo) ou `"quadro"` (a linha do quadro de vagas)."""
    do_quadro = alvo == "quadro"
    return {
        "targetKind": "FROM_VACANCY_TABLE" if do_quadro else "FIXED",
        "targetCount": None if do_quadro else alvo,
        "surplusCount": excedente,
        "tieOutcome": empate,
        "governedStage": governa,
        "continuation": "ALLOWED" if continua else "NONE",
    }


def marco(
    codigo,
    nome,
    *,
    forma,
    etapas=(),
    operacao="SOMA_PONDERADA",
    desempates=(),
    recurso,
    regra_de_corte,
):
    """Um marco classificatório. `recurso` é `None` (o edital não fala), `False` (nega) ou dias."""
    item = {
        "id": nova(),
        "code": codigo,
        "name": nome,
        "orderProduction": forma,
        "stages": list(etapas),
        "operation": operacao,
        "normalization": "NENHUMA",
        "rounding": dict(ARREDONDAMENTO),
        "tiebreakers": [
            {"id": nova(), "order": ordem, **desempate} for ordem, desempate in enumerate(desempates, start=1)
        ],
        "drawMethod": None,
        "cutRule": regra_de_corte,
    }
    if recurso is False:
        item["appealWindow"] = {"admits": False, "durationDays": None, "unit": "DIAS_CORRIDOS"}
    elif recurso is not None:
        item["appealWindow"] = {"admits": True, "durationDays": recurso, "unit": "DIAS_CORRIDOS"}
    return item


def por_etapa(etapa_id):
    return {
        "type": "MAIOR_PONTUACAO_NA_ETAPA",
        "parameters": {"stageId": etapa_id},
        "whenMissing": "ULTIMO_NO_CRITERIO",
    }


def por_fato(fato_id, *, maior):
    return {
        "type": "MAIOR_VALOR_DE_FATO" if maior else "MENOR_VALOR_DE_FATO",
        "parameters": {"factId": fato_id},
        "whenMissing": "ULTIMO_NO_CRITERIO",
    }


def fato(codigo, rotulo, tipo):
    return {"id": nova(), "code": codigo, "label": rotulo, "type": tipo}


def nascimento():
    """O fato que sustenta "o mais idoso": menor data de nascimento vence."""
    return fato("NASCIMENTO", "Data de nascimento", "DATA")


def data_do_evento(payload, evento_id):
    evento = next(e for e in payload["schedule"] if str(e["id"]) == str(evento_id))
    inicio = evento["startAt"]
    if isinstance(inicio, str):
        inicio = datetime.fromisoformat(inicio)
    return inicio.astimezone(ZONA)


def dias_de_recurso(payload, resultado_id, recurso_id):
    """O prazo de recurso em dias corridos, lido do Cronograma do edital: do dia do resultado ao
    último dia do período de recurso. O edital do Cefor não escreve o prazo em dias; escreve o
    período no cronograma, e é dele que o número sai."""
    resultado = data_do_evento(payload, resultado_id).date()
    recurso = evento(payload, recurso_id)
    fim = recurso["endAt"] or recurso["startAt"]
    if isinstance(fim, str):
        fim = datetime.fromisoformat(fim)
    return max((fim.astimezone(ZONA).date() - resultado).days, 1)


def fim_das_inscricoes(payload):
    inscricao = next(e for e in payload["schedule"] if e.get("isRegistrationPeriod"))
    fim = inscricao["endAt"]
    if isinstance(fim, str):
        fim = datetime.fromisoformat(fim)
    return fim.astimezone(ZONA)


def metodo_da_loteria(ctx, payload):
    """O método do sorteio do GPS, com a Loteria Federal por fonte (116).

    **A extração é a primeira de quarta ou sábado depois do dia em que as inscrições terminam.** O
    GPS congela a relação de participantes depois do fim das inscrições e exige que a extração seja
    posterior ao congelamento (102): a de véspera do sorteio, que o cronograma histórico sugeriria,
    cai antes do fim das inscrições e é recusada.

    O número do concurso é estimado a partir do último que a Caixa publicou, contando as extrações
    de quarta e sábado até a data: serve só para a base ser publicável. **A extração não acompanha
    o modelo** (FR-9023): o Edital derivado nasce sem ela, e a publicação a pede de novo.
    """
    dia = fim_das_inscricoes(payload).date() + timedelta(days=1)
    while dia.weekday() not in (2, 5):
        dia += timedelta(days=1)
    return {
        "algorithm": "IFES-SORTEIO-SHA256-v1",
        "source": "Loteria Federal",
        "occurrence": str(ctx.concurso_para(dia)),
        "occurrenceAt": datetime.combine(dia, time(20, 0), tzinfo=ZONA).isoformat(),
        "derivation": (
            "A primeira extração da Loteria Federal, de quarta-feira ou sábado, posterior ao "
            "encerramento das inscrições."
        ),
        "normalization": {
            "rule": "DIGITOS_EM_SEQUENCIA",
            "text": "Os cinco números sorteados, na ordem dos prêmios.",
        },
        "substitutionRule": {
            "rule": "OCORRENCIA_SEGUINTE_DA_MESMA_FONTE",
            "text": ("Não havendo extração na data prevista, vale a extração seguinte da mesma fonte."),
        },
    }


def etapa(payload, etapa_id):
    return next(e for e in payload["stages"] if str(e["id"]) == str(etapa_id))


def evento(payload, evento_id):
    return next(e for e in payload["schedule"] if str(e["id"]) == str(evento_id))


def pesar(payload, etapa_id, peso="1"):
    """O peso da Etapa no marco que a enumera. O GPS não presume peso: quem enumera declara, mesmo
    quando a Etapa é a única — e aí o peso é 1, que não altera nota nenhuma."""
    etapa(payload, etapa_id)["weight"] = Decimal(peso)


def rotular(payload, etapa_id, favoravel, desfavoravel):
    item = etapa(payload, etapa_id)
    item["rotuloFavoravel"], item["rotuloDesfavoravel"] = favoravel, desfavoravel


def publicacao_propria(payload, etapa_id, *, preliminar, recurso, definitiva, convocacao=None):
    """A publicação própria da Etapa (185): os Eventos do Cronograma que a divulgam.

    Liga Eventos que **já vieram do edital** — resultado preliminar, período de recurso e resultado
    depois do recurso — à Etapa a que pertencem. Não cria Evento. **Só a Etapa decisória restrita
    por Modalidade a admite** (a verificação da autodeclaração): na análise documental de todos, o
    resultado e o recurso são os do marco.
    """
    etapa(payload, etapa_id)["ownResultPublication"] = True
    papeis = {"PRELIMINAR": preliminar, "RECURSO": recurso, "DEFINITIVA": definitiva}
    if convocacao:
        papeis["CONVOCACAO"] = convocacao
    for papel, evento_id in papeis.items():
        evento(payload, evento_id)["stageResult"] = {"stageId": str(etapa_id), "role": papel}


def restringir(payload, etapa_id, codigos, *, pareceres=None, regra=None, desfavoravel, ausencia):
    """A Etapa restrita às listas reservadas (163), com o efeito do desfecho (164) e a deliberação
    (165). `desfavoravel` e `ausencia`: `"RESERVE_REMOVAL"` (sai da reserva e segue na ampla) ou
    `"ELIMINATION"`."""
    item = etapa(payload, etapa_id)
    item["modalityCodes"] = list(codigos)
    item["unfavorableOutcomeEffect"] = desfavoravel
    item["absenceEffect"] = ausencia
    if pareceres:
        item["evaluationsPerRegistration"] = pareceres
        item["deliberationRule"] = regra


# -------------------------------------------------------------------------------------------------
# E1 — Ingresso por sorteio, sem reserva de vagas (58/2026)
# -------------------------------------------------------------------------------------------------


def sorteio_sem_reserva(payload, ctx):
    analise = ctx.id("et-analise-documental")
    payload["drawMethod"] = metodo_da_loteria(ctx, payload)
    for perfil in payload["profiles"]:
        perfil["callForm"] = "PUBLICATION"
        perfil["classificationMilestones"] = [
            marco(
                f"SORTEIO-{perfil['code']}",
                "Sorteio eletrônico",
                forma="POR_SORTEIO",
                recurso=dias_de_recurso(payload, ctx.id("ev-07"), ctx.id("ev-08")),
                regra_de_corte=corte(
                    alvo=perfil["immediateVacancies"], excedente=30, governa=analise, continua=True
                ),
            )
        ]
    return payload


# -------------------------------------------------------------------------------------------------
# E1b — Chamada pública com cadastro por sorteio (69/2026)
# -------------------------------------------------------------------------------------------------


def chamada_publica_por_sorteio(payload, ctx):
    payload["drawMethod"] = metodo_da_loteria(ctx, payload)
    for perfil in payload["profiles"]:
        perfil["callForm"] = "PUBLICATION"
        perfil["classificationMilestones"] = [
            marco(
                f"SORTEIO-{perfil['code']}",
                "Sorteio para classificação do cadastro",
                forma="POR_SORTEIO",
                recurso=False,
                regra_de_corte=corte(alvo=perfil["immediateVacancies"], continua=True),
            )
        ]
    return payload


# -------------------------------------------------------------------------------------------------
# E2 — Ingresso por sorteio com reserva de vagas e heteroidentificação (28/2026)
# -------------------------------------------------------------------------------------------------


def sorteio_com_reserva(payload, ctx):
    documental = ctx.id("et-documental")
    ppi = ctx.id("et-autodeclaracao-ppi")
    pcd = ctx.id("et-verificacao-pcd")
    payload["drawMethod"] = metodo_da_loteria(ctx, payload)
    for perfil in payload["profiles"]:
        perfil["callForm"] = "PUBLICATION"
        perfil["vacancyReversion"] = {"kind": "ON_EXHAUSTION"}
        perfil["classificationMilestones"] = [
            marco(
                f"SORTEIO-{perfil['code']}",
                "Sorteio eletrônico",
                forma="POR_SORTEIO",
                recurso=dias_de_recurso(payload, ctx.id("ev-08"), ctx.id("ev-09")),
                regra_de_corte=corte(alvo="quadro", excedente=15, governa=documental),
            )
        ]
    restringir(payload, ppi, ["PPI"], desfavoravel="RESERVE_REMOVAL", ausencia="RESERVE_REMOVAL")
    rotular(payload, pcd, "Elegível", "Não elegível")
    restringir(payload, pcd, ["PcD"], desfavoravel="RESERVE_REMOVAL", ausencia="RESERVE_REMOVAL")
    publicacao_propria(
        payload,
        ppi,
        convocacao=ctx.id("ev-11"),
        preliminar=ctx.id("ev-13"),
        recurso=ctx.id("ev-14"),
        definitiva=ctx.id("ev-15"),
    )
    return payload


# -------------------------------------------------------------------------------------------------
# E3 — Ingresso por análise de títulos, com reserva de vagas (154/2025)
# -------------------------------------------------------------------------------------------------

# O quadro que o edital publica em cada polo, somadas as duas partes (público geral: 25 de ampla,
# 2 PcD e 9 PPI; reserva dos professores da SECTI: 2, 1 e 1). A subdivisão por público não tem
# representação no GPS, e por isso este modelo aguarda revisão de domínio (ver catálogo).
QUADRO_DO_154 = {"ampla": 27, "PcD": 3, "PPI": 10}


def titulos_com_reserva(payload, ctx):
    titulos = ctx.id("et-titulos")
    documental = ctx.id("et-documental")
    ppi = ctx.id("et-heteroidentificacao")
    pcd = ctx.id("et-pcd")
    pesar(payload, titulos)
    for perfil in payload["profiles"]:
        perfil["callForm"] = "PUBLICATION"
        perfil["vacancyReversion"] = {"kind": "ON_BALANCE"}
        linhas = [{"id": nova(), "modalityId": None, "immediateVacancies": QUADRO_DO_154["ampla"]}]
        for modalidade in perfil["competitionModalities"]:
            if str(modalidade["id"]) == str(perfil.get("generalCompetitionModalityId")):
                continue
            linhas.append(
                {
                    "id": nova(),
                    "modalityId": modalidade["id"],
                    "immediateVacancies": QUADRO_DO_154[modalidade["code"]],
                }
            )
        perfil["vacancyTable"] = linhas
        experiencia = fato("EXPERIENCIA", "Experiência profissional no perfil, em meses", "INTEIRO")
        idade = nascimento()
        perfil["declaredFacts"] = [experiencia, idade]
        perfil["classificationMilestones"] = [
            marco(
                f"TITULOS-{perfil['code']}",
                "Classificação pela Prova de Títulos",
                forma="POR_PONTUACAO",
                etapas=[titulos],
                desempates=[
                    por_fato(experiencia["id"], maior=True),
                    por_fato(idade["id"], maior=False),
                ],
                recurso=dias_de_recurso(payload, ctx.id("ev-04"), ctx.id("ev-05")),
                regra_de_corte=corte(alvo="quadro", governa=documental),
            )
        ]
    restringir(payload, ppi, ["PPI"], desfavoravel="RESERVE_REMOVAL", ausencia="RESERVE_REMOVAL")
    rotular(payload, pcd, "Elegível", "Não elegível")
    restringir(payload, pcd, ["PcD"], desfavoravel="RESERVE_REMOVAL", ausencia="RESERVE_REMOVAL")
    publicacao_propria(
        payload,
        ppi,
        convocacao=ctx.id("ev-07"),
        preliminar=ctx.id("ev-09"),
        recurso=ctx.id("ev-10"),
        definitiva=ctx.id("ev-11"),
    )
    return payload


# -------------------------------------------------------------------------------------------------
# B1 — Bolsistas por títulos e entrevista, com vagas (14/2026)
# -------------------------------------------------------------------------------------------------


def titulos_e_entrevista(payload, ctx):
    titulos = ctx.id("et-titulos")
    entrevista = ctx.id("et-entrevista")
    pesar(payload, titulos)
    pesar(payload, entrevista)
    for perfil in payload["profiles"]:
        perfil["callForm"] = "PUBLICATION"
        idade = nascimento()
        docencia = fato("DOCENCIA_EAD", "Experiência na docência em EaD, em meses", "INTEIRO")
        perfil["declaredFacts"] = [idade, docencia]
        perfil["classificationMilestones"] = [
            marco(
                f"TITULOS-{perfil['code']}",
                "Classificação da Prova de Títulos",
                forma="POR_PONTUACAO",
                etapas=[titulos],
                desempates=[por_fato(idade["id"], maior=False)],
                recurso=dias_de_recurso(payload, ctx.id("ev-04"), ctx.id("ev-05")),
                regra_de_corte=corte(alvo=10, governa=entrevista, continua=False),
            ),
            marco(
                f"FINAL-{perfil['code']}",
                "Classificação final",
                forma="POR_PONTUACAO",
                etapas=[titulos, entrevista],
                operacao="MEDIA_PONDERADA",
                desempates=[
                    por_fato(idade["id"], maior=False),
                    por_fato(docencia["id"], maior=True),
                ],
                recurso=dias_de_recurso(payload, ctx.id("ev-10"), ctx.id("ev-11")),
                regra_de_corte=corte(alvo=perfil["immediateVacancies"], excedente=9, continua=False),
            ),
        ]
    return payload


# -------------------------------------------------------------------------------------------------
# B2 e B3 — Cadastro de reserva por títulos, com reserva por ordem de convocação (89 e 114/2026)
# -------------------------------------------------------------------------------------------------

# A tabela do item 12.2 do 89/2026 e do 114/2026, posição a posição (a mesma nos dois editais;
# conferida contra o PDF em evidencias/verificacao/verificacao-edital-114-2026.json). O edital
# subdivide a PPIQ em pretos/pardos, indígenas (9ª e 39ª) e quilombolas (26ª); o GPS tem uma
# Modalidade só, e as três viram PPIQ.
ORDEM_DE_CONVOCACAO_50 = (
    "AC PcD PPIQ AC AC PPIQ AC AC PPIQ AC "
    "AC PcD PPIQ AC AC PPIQ AC AC PPIQ AC "
    "AC PcD PPIQ AC AC PPIQ AC AC PPIQ AC "
    "AC PcD PPIQ AC AC PPIQ AC AC PPIQ AC "
    "AC PcD PPIQ AC AC PPIQ AC PPIQ PPIQ PTT"
).split()


def _reserva_por_ordem(perfil):
    """O quadro só de reserva (zero vaga em cada lista) e a sequência de convocação (184)."""
    ampla = str(perfil.get("generalCompetitionModalityId"))
    por_codigo = {m["code"]: str(m["id"]) for m in perfil["competitionModalities"]}
    linhas = [{"id": nova(), "modalityId": None, "immediateVacancies": 0}]
    for modalidade in perfil["competitionModalities"]:
        if str(modalidade["id"]) != ampla:
            linhas.append({"id": nova(), "modalityId": modalidade["id"], "immediateVacancies": 0})
    perfil["vacancyTable"] = linhas
    perfil["convocationSequence"] = {
        "positions": [None if codigo == "AC" else por_codigo[codigo] for codigo in ORDEM_DE_CONVOCACAO_50],
        "endRule": "RESTART",
    }


def _verificacao_pp(payload, ctx, *, convocacao, preliminar, recurso, definitiva):
    pp = ctx.id("et-verificacao-pp")
    restringir(payload, pp, ["PPIQ"], desfavoravel="RESERVE_REMOVAL", ausencia="ELIMINATION")
    publicacao_propria(
        payload,
        pp,
        convocacao=ctx.id(convocacao),
        preliminar=ctx.id(preliminar),
        recurso=ctx.id(recurso),
        definitiva=ctx.id(definitiva),
    )


def cadastro_por_titulos_com_reserva(payload, ctx):
    titulos = ctx.id("et-prova-de-titulos")
    pesar(payload, titulos)
    for perfil in payload["profiles"]:
        perfil["callForm"] = "PUBLICATION"
        _reserva_por_ordem(perfil)
        idade = nascimento()
        tutoria = fato("MEDIACAO_EAD", "Experiência em mediação pedagógica em EaD, em meses", "INTEIRO")
        perfil["declaredFacts"] = [idade, tutoria]
        perfil["classificationMilestones"] = [
            marco(
                f"TITULOS-{perfil['code']}",
                "Classificação da Prova de Títulos",
                forma="POR_PONTUACAO",
                etapas=[titulos],
                desempates=[
                    por_fato(idade["id"], maior=False),
                    por_fato(tutoria["id"], maior=True),
                ],
                recurso=dias_de_recurso(payload, ctx.id("ev-04"), ctx.id("ev-05")),
                regra_de_corte=corte(alvo="quadro", continua=True),
            )
        ]
    _verificacao_pp(payload, ctx, convocacao="ev-08", preliminar="ev-10", recurso="ev-11", definitiva="ev-12")
    return payload


def cadastro_com_prova_didatica(payload, ctx):
    titulos = ctx.id("et-prova-de-titulos")
    didatica = ctx.id("et-prova-de-desempenho-didatico")
    for perfil in payload["profiles"]:
        perfil["callForm"] = "PUBLICATION"
        _reserva_por_ordem(perfil)
        idade = nascimento()
        docencia = fato("DOCENCIA_EAD", "Experiência em docência em EaD, em meses", "INTEIRO")
        perfil["declaredFacts"] = [idade, docencia]
        desempates = [por_fato(idade["id"], maior=False), por_fato(docencia["id"], maior=True)]
        perfil["classificationMilestones"] = [
            marco(
                f"TITULOS-{perfil['code']}",
                "Classificação da Prova de Títulos",
                forma="POR_PONTUACAO",
                etapas=[titulos],
                desempates=desempates,
                recurso=dias_de_recurso(payload, ctx.id("ev-04"), ctx.id("ev-05")),
                regra_de_corte=corte(alvo=4, governa=didatica, continua=False),
            ),
            marco(
                f"FINAL-{perfil['code']}",
                "Classificação final",
                forma="POR_PONTUACAO",
                etapas=[titulos, didatica],
                operacao="MEDIA_PONDERADA",
                desempates=desempates,
                recurso=dias_de_recurso(payload, ctx.id("ev-10"), ctx.id("ev-11")),
                regra_de_corte=corte(alvo="quadro", continua=True),
            ),
        ]
    _verificacao_pp(payload, ctx, convocacao="ev-13", preliminar="ev-15", recurso="ev-16", definitiva="ev-17")
    return payload


# -------------------------------------------------------------------------------------------------
# B4 — Bolsista por carta de apresentação e entrevista (47/2025)
# -------------------------------------------------------------------------------------------------


def carta_e_entrevista(payload, ctx):
    entrevista = ctx.id("et-entrevista")
    pesar(payload, entrevista)
    for perfil in payload["profiles"]:
        perfil["callForm"] = "PUBLICATION"
        projeto = fato("EXPERIENCIA_NO_PROJETO", "Experiência no projeto", "INTEIRO")
        area = fato("EXPERIENCIA_NA_AREA", "Experiência na área de atuação", "INTEIRO")
        idade = nascimento()
        perfil["declaredFacts"] = [projeto, area, idade]
        perfil["classificationMilestones"] = [
            marco(
                f"ENTREVISTA-{perfil['code']}",
                "Classificação pela entrevista",
                forma="POR_PONTUACAO",
                etapas=[entrevista],
                desempates=[
                    por_fato(projeto["id"], maior=True),
                    por_fato(area["id"], maior=True),
                    por_fato(idade["id"], maior=False),
                ],
                recurso=None,
                regra_de_corte=corte(alvo=perfil["immediateVacancies"], continua=True),
            )
        ]
    return payload


COMPOSICOES = {
    "sorteio_sem_reserva": sorteio_sem_reserva,
    "chamada_publica_por_sorteio": chamada_publica_por_sorteio,
    "sorteio_com_reserva": sorteio_com_reserva,
    "titulos_com_reserva": titulos_com_reserva,
    "titulos_e_entrevista": titulos_e_entrevista,
    "cadastro_por_titulos_com_reserva": cadastro_por_titulos_com_reserva,
    "cadastro_com_prova_didatica": cadastro_com_prova_didatica,
    "carta_e_entrevista": carta_e_entrevista,
}
