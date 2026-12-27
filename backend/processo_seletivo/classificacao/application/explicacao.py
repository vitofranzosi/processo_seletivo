"""A explicação da ordem, do cálculo de agora ou do ato emitido (228).

**A ordem mostrada continua sendo a do motor, ou a gravada.** Aqui se refaz a mesma partição com o
caminho registrado (`ordenar_com_trajetoria`), confere-se que ela dá a mesma ordem, e só então se
explica. Se não der, a resposta é `None`, e a tela mostra a ordem sem explicação (FR-13005).

**No ato, tudo vem do que ele congelou** (FR-13040): a versão citada, os Resultados do universo e os
valores de desempate da própria posição, pela reprodução que a `015` já tinha. A FR-047 dela proíbe
expor a reprodução como operação, e continua proibindo: nada aqui grava, tem rota ou produz ato — a
posição que a tela mostra é a gravada, e a refeitura só diz por que ela é aquela.
"""

from decimal import Decimal

from django.db.models import Exists, OuterRef, Q

from processo_seletivo.avaliacoes.domain.barema import barema_da_versao
from processo_seletivo.classificacao.application.reproducao import (
    divergencias_da_reproducao,
    reproduzir_ato,
)
from processo_seletivo.classificacao.domain import explicacao as dominio
from processo_seletivo.classificacao.domain.combinacao import RegraIncompleta
from processo_seletivo.classificacao.domain.desempate import ordenar_com_trajetoria
from processo_seletivo.classificacao.domain.universo import por_identidade
from processo_seletivo.classificacao.models import Corte, ItemDoCorte
from processo_seletivo.coincidencias.models import EfeitoDaInscricao
from processo_seletivo.editais.domain import alcance as alcance_da_etapa
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.resultados.application.prontidao import perfis_que_cortam
from processo_seletivo.resultados.application.selectors import conteudos_das_versoes
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError

ORIGEM_SORTEIO = "SORTEIO"

SEM_EFEITO = "Sem efeito, por decisão registrada na análise de CPF coincidente"
#: O que se diz quando nenhum registro explica a ausência. Inventar um motivo seria pior.
NAO_CONSIDERADA = "Fora do cálculo, sem motivo registrado que esta página saiba ler"
#: Por que a faixa não levou alguém: considerou e deixou de fora, nem considerou, ou ainda não saiu.
FORA, SEM_ITEM, ESPERA = "fora", "sem_item", "espera"


def da_proposta(proposta):
    """A explicação da ordem calculada agora, ou `None` quando ela não se confirma."""
    return _explicar(
        conteudo=proposta["versao"].content,
        marco=proposta["marco"],
        etapas=proposta["etapas"],
        posicoes=proposta["posicoes"],
        resultados=[r for item in proposta["posicoes"] for r in item["resultados"]],
    )


def do_ato(ato):
    """A explicação do ato emitido, pela norma e pelos dados que ele congelou, ou `None`.

    O ato de sorteio não se explica por nota nem por critério, e quem chama o trata antes.
    """
    if (ato.universo or {}).get("origem") == ORIGEM_SORTEIO:
        return None
    try:
        reproduzido = reproduzir_ato(ato)
    except (DomainError, RegraIncompleta):
        return None
    if divergencias_da_reproducao(ato, reproduzido=reproduzido):
        return None
    conteudo = ato.versao.content
    perfil = por_identidade(conteudo.get("profiles"), ato.perfil_id)
    return _explicar(
        conteudo=conteudo,
        marco=por_identidade(perfil.get("classificationMilestones"), ato.marco_id),
        etapas={str(item["id"]): item for item in conteudo.get("stages") or []},
        posicoes=reproduzido["posicoes"],
        resultados=[item["id"] for item in ato.universo.get("stageResults") or []],
    )


def _explicar(*, conteudo, marco, etapas, posicoes, resultados):
    criterios = sorted(marco.get("tiebreakers") or [], key=lambda item: item.get("order") or 0)
    precedencia = (
        grupos_de_prioridade.precedencia(conteudo) if grupos_de_prioridade.prioriza(marco) else None
    )
    linhas = ordenar_com_trajetoria(posicoes, criterios, precedencia=precedencia)
    if dominio.chave_da_ordem(linhas) != dominio.chave_da_ordem(posicoes):
        return None
    procedencia = _procedencia_das_notas(resultados)
    por_id = {str(item["inscricao_id"]): item for item in linhas}
    por_inscricao = {}
    for item, razao in zip(linhas, dominio.razoes(linhas), strict=True):
        inscricao = str(item["inscricao_id"])
        conta = dominio.conta(marco, etapas, item["pontuacoes"], item["pontuacao"])
        if conta is None and item["pontuacao"] is not None:
            return None
        for parcela in (conta or {}).get("parcelas") or []:
            parcela.update(procedencia.get((inscricao, parcela["etapa_id"])) or {})
        por_inscricao[inscricao] = {
            "razao": razao,
            "conta": conta,
            "comparacao": dominio.comparacao(item, criterios, por_id),
        }
    return {"criterios": criterios, "linhas": linhas, "por_inscricao": por_inscricao}


def _procedencia_das_notas(ids):
    """`{(inscrição, Etapa): {ficha, de_recurso}}` — de onde veio cada nota (FR-13007).

    **Por identidade do universo, e não por vigência**: o Resultado que o ato leu pode ter sido
    superado depois, e é o que ele leu que explica a posição.

    A ficha é a da versão que o Resultado cita — a da Avaliação ou, no recurso que corrigiu critério
    a critério, a da Decisão (146, FR-5228) —, e só sai quando as parcelas somam a nota. O recurso
    que fixou só o total não tem ficha que o some, e mostrar a antiga ao lado dele daria uma conta
    que não fecha.
    """
    linhas = list(
        ResultadoEtapa.objects.filter(pk__in=ids).values(
            "inscricao_id",
            "etapa_id",
            "versao_id",
            "pontuacao",
            "origem",
            "avaliacao__criterios",
            "decisao__criterios",
        )
    )
    for linha in linhas:
        linha["criterios"] = linha["avaliacao__criterios"] or linha["decisao__criterios"]
    conteudos = conteudos_das_versoes(
        {linha["versao_id"] for linha in linhas if linha["criterios"]}
    )
    baremas, saida = {}, {}
    for linha in linhas:
        etapa = str(linha["etapa_id"])
        chave = (linha["versao_id"], etapa)
        if linha["criterios"] and chave not in baremas:
            baremas[chave] = barema_da_versao(conteudos.get(linha["versao_id"]) or {}, etapa)
        saida[(str(linha["inscricao_id"]), etapa)] = {
            "ficha": _ficha(baremas.get(chave), linha["criterios"], linha["pontuacao"]),
            "de_recurso": linha["origem"] == ResultadoEtapa.Origem.RECURSO,
        }
    return saida


def _ficha(barema, detalhamento, pontuacao):
    if not barema or not detalhamento or pontuacao is None:
        return None
    afirmado = {str(item.get("criterionId")): item for item in detalhamento}
    linhas = [
        {
            "nome": criterio.get("name") or "",
            "quantidade": (afirmado.get(str(criterio["id"])) or {}).get("quantidade"),
            "unidade": criterio.get("unitLabel") or "",
            "parcela": Decimal(
                str((afirmado.get(str(criterio["id"])) or {}).get("parcela") or "0")
            ),
            "maxima": criterio.get("maximumScore"),
        }
        for criterio in barema
    ]
    return linhas if sum(item["parcela"] for item in linhas) == pontuacao else None


# --- Quem não chegou à classificação --------------------------------------------------------------


def quem_nao_chegou(*, edital, conteudo, perfil_id, marco, lista_id, participantes, em=None):
    """Quem se inscreveu nesta lista e o cálculo não considerou, por motivo (FR-13050, FR-13051).

    `[(motivo, [inscrição])]`, na ordem das Etapas. `em` é o instante do ato: com ele, valem os
    Resultados, as faixas e as inscrições **daquela data** — tudo append-only e datado, de modo que
    o recurso deferido depois não muda por que alguém ficou de fora antes. Sem ele, vale o de agora.

    Número fixo de consultas, que não cresce com as inscrições.
    """
    enviadas = _enviadas(edital, em).filter(profile_id=perfil_id)
    if lista_id is not None:
        enviadas = enviadas.filter(modality_id=lista_id)
    fora = {
        item["id"]: item
        for item in enviadas.order_by("nome", "id").values("id", "nome", "protocolo", "modality_id")
        if str(item["id"]) not in participantes
    }
    if not fora:
        return []
    etapas = sorted(conteudo.get("stages") or [], key=lambda item: item.get("order") or 0)
    enumeradas = {str(item) for item in marco.get("stages") or []}
    ultima = max(
        (item.get("order") or 0 for item in etapas if str(item["id"]) in enumeradas), default=0
    )
    ate_o_marco = {str(item["id"]): item for item in etapas if (item.get("order") or 0) <= ultima}
    resultados = _resultados(fora, em)
    faixas = fora_da_faixa(edital, perfil_id, fora, ate_o_marco, resultados, em, conteudo=conteudo)
    alcances = {
        identidade: alcance_da_etapa.modalidades_alcancadas(conteudo, etapa)
        for identidade, etapa in ate_o_marco.items()
        if (etapa.get("order") or 0) < ultima
    }
    sem_efeito = sem_efeito_pelo_cpf(edital, fora, em)

    por_motivo = {}
    for identidade, inscricao in fora.items():
        ordem, motivo = _motivo(
            ate_o_marco,
            {
                etapa
                for etapa, alcancadas in alcances.items()
                if alcancadas is None or str(inscricao["modality_id"]) in map(str, alcancadas)
            },
            resultados.get(identidade) or {},
            faixas.get(identidade) or {},
            lista_id,
            sem_efeito=identidade in sem_efeito,
        )
        por_motivo.setdefault((ordem, motivo), []).append(inscricao)
    return [(motivo, pessoas) for (_, motivo), pessoas in sorted(por_motivo.items())]


def _enviadas(edital, em):
    """As inscrições enviadas do Edital, agora ou no instante `em`."""
    enviadas = Inscricao.objects.filter(edital=edital)
    if em is None:
        return enviadas.filter(status=Inscricao.Status.SUBMETIDA)
    return enviadas.filter(submitted_at__lte=em).filter(
        Q(status=Inscricao.Status.SUBMETIDA) | Q(cancelamento__cancelada_em__gt=em)
    )


def _resultados(inscricoes, em):
    consulta = ResultadoEtapa.vigentes.filter(inscricao_id__in=inscricoes)
    if em is not None:
        consulta = ResultadoEtapa.objects.filter(
            inscricao_id__in=inscricoes, consolidado_em__lte=em
        ).exclude(
            Exists(
                ResultadoEtapa.objects.filter(
                    resultado_anterior=OuterRef("pk"), consolidado_em__lte=em
                )
            )
        )
    saida = {}
    for inscricao, etapa, consequencia in consulta.values_list(
        "inscricao_id", "etapa_id", "consequencia"
    ):
        saida.setdefault(inscricao, {})[str(etapa)] = consequencia
    return saida


def fora_da_faixa(edital, perfil_id, inscricoes, etapas, resultados, em, *, conteudo):
    """`{inscrição: {Etapa governada: FORA, SEM_ITEM ou ESPERA}}` de quem a faixa não levou.

    A pergunta é a da participação (`resultados.application.prontidao._dentro_da_faixa`): havendo
    faixa vigente da lista da pessoa, ou da ampla, ela segue se alguma a alcançou. E **a faixa da
    reserva deixa de contar para quem uma Etapa anterior retirou da reserva** (164, FR-7013).

    `SEM_ITEM` é quem a faixa nem considerou, por não estar na ordem que ela leu: tipicamente, quem
    voltou por recurso depois de ela ser definida. `ESPERA` é quem depende de uma faixa que o
    Edital manda definir e ainda não saiu para a lista dela (014, FR-214, emendada).
    """
    cortes = Corte.objects.filter(
        edital=edital, perfil_id=perfil_id, etapa_governada_id__in=list(etapas)
    )
    if em is None:
        cortes = cortes.filter(
            Q(raiz__isnull=True, sucessores__isnull=True)
            | Q(raiz__isnull=False, raiz__sucessores__isnull=True)
        )
    else:
        sucedido = Corte.objects.filter(emitido_em__lte=em)
        cortes = cortes.filter(emitido_em__lte=em).exclude(
            Exists(sucedido.filter(corte_anterior=OuterRef("pk")))
            | Exists(sucedido.filter(corte_anterior=OuterRef("raiz_id")))
        )
    vigentes = {
        corte: (str(governada), lista)
        for corte, governada, lista in cortes.values_list("id", "etapa_governada_id", "lista_id")
    }
    cortam = {
        etapa for etapa in etapas if str(perfil_id) in perfis_que_cortam(edital, etapa, conteudo)
    }
    if not vigentes and not cortam:
        return {}
    progrediu, considerada = set(), set()
    for inscricao, corte, consequencia in ItemDoCorte.objects.filter(
        corte_id__in=vigentes, inscricao_id__in=inscricoes
    ).values_list("inscricao_id", "corte_id", "consequencia"):
        governada, lista = vigentes[corte]
        considerada.add((inscricao, governada))
        if consequencia == ItemDoCorte.Consequencia.PROGREDIU:
            progrediu.add((inscricao, governada, lista))
    das_faixas = set(vigentes.values())
    saida = {}
    for identidade, inscricao in inscricoes.items():
        modalidade = inscricao["modality_id"]
        for governada in cortam | {governada for governada, _ in das_faixas}:
            listas = {None, modalidade}
            if not any((governada, lista) in das_faixas for lista in listas):
                if governada in cortam:
                    saida.setdefault(identidade, {})[governada] = ESPERA
                continue
            if _retirada_antes(etapas, resultados.get(identidade) or {}, governada):
                listas = {None}
            if any((identidade, governada, lista) in progrediu for lista in listas):
                continue
            saida.setdefault(identidade, {})[governada] = (
                FORA if (identidade, governada) in considerada else SEM_ITEM
            )
    return saida


def _retirada_antes(etapas, resultados, governada):
    limite = etapas[governada].get("order") or 0
    return any(
        consequencia == ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA
        and etapa in etapas
        and (etapas[etapa].get("order") or 0) < limite
        for etapa, consequencia in resultados.items()
    )


def sem_efeito_pelo_cpf(edital, inscricoes, em):
    """As que a análise de CPF coincidente deixou sem efeito, ou trocou por outra (182).

    **Pela decisão que valia no instante perguntado**: a revisão troca a decisão, e a que veio
    depois do ato não explica por que ele não considerou alguém (FR-13051). O caso em que sobrou uma
    identidade só não tem mais efeito nenhum (190, FR-9226).
    """
    efeitos = EfeitoDaInscricao.objects.filter(inscricao_id__in=inscricoes).exclude(
        efeito=EfeitoDaInscricao.Efeito.EFETIVA
    )
    if em is None:
        efeitos = efeitos.filter(decisao__sucessora__isnull=True)
    else:
        efeitos = efeitos.filter(decisao__decidida_em__lte=em).exclude(
            decisao__sucessora__decidida_em__lte=em
        )
    do_cpf = dict(efeitos.values_list("inscricao_id", "decisao__caso__cpf_normalizado"))
    if not do_cpf:
        return set()
    identidades = {}
    for cpf, identidade in (
        _enviadas(edital, em)
        .filter(cpf_normalizado__in=set(do_cpf.values()))
        .values_list("cpf_normalizado", "identity_subject")
    ):
        identidades.setdefault(cpf, set()).add(identidade)
    return {inscricao for inscricao, cpf in do_cpf.items() if len(identidades.get(cpf) or ()) > 1}


def _motivo(etapas, alcancada_por, resultados, faixas, lista_id, *, sem_efeito=False):
    """`(ordem, motivo)` — o primeiro na ordem do certame: é nele que a pessoa parou.

    O que foi **decidido** vem antes do que **falta**: quem a análise de CPF deixou sem efeito nunca
    terá resultado, e dizê-lo pendente mandaria a comissão procurar uma avaliação que não existe.
    """
    for identidade, etapa in etapas.items():
        ordem, nome = etapa.get("order") or 0, etapa.get("name") or ""
        if faixas.get(identidade) == FORA:
            return ordem, f"Fora da faixa que leva à Etapa {nome}"
        consequencia = resultados.get(identidade)
        if consequencia == ResultadoEtapa.Consequencia.ELIMINADA:
            return ordem, f"Eliminação na Etapa {nome}"
        if consequencia == ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA and lista_id is not None:
            return ordem, f"Deixou de concorrer pela reserva na Etapa {nome}; segue na ampla"
    depois_de_todas = len(etapas) + max(
        (etapa.get("order") or 0 for etapa in etapas.values()), default=0
    )
    if sem_efeito:
        return depois_de_todas, SEM_EFEITO
    for identidade, etapa in etapas.items():
        ordem, nome = etapa.get("order") or 0, etapa.get("name") or ""
        if faixas.get(identidade) == SEM_ITEM:
            return ordem, (
                f"A faixa que leva à Etapa {nome} foi definida sem esta inscrição, que não estava "
                "na ordem naquele momento"
            )
        if faixas.get(identidade) == ESPERA:
            return ordem, f"À espera da faixa que leva à Etapa {nome}, ainda não definida"
        if identidade in alcancada_por and identidade not in resultados:
            return ordem, f"Sem resultado na Etapa {nome}"
    return depois_de_todas, NAO_CONSIDERADA


__all__ = [
    "ESPERA",
    "FORA",
    "SEM_ITEM",
    "da_proposta",
    "do_ato",
    "fora_da_faixa",
    "quem_nao_chegou",
    "sem_efeito_pelo_cpf",
]
