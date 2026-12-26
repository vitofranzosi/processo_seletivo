"""Detecta atos que congelaram participação diferente da vigente, sem reescrevê-los (182)."""

from django.db.models import Q
from django.utils import timezone

from processo_seletivo.coincidencias.application.participacao import aferir
from processo_seletivo.divulgacao.models import PublicacaoDasInscricoes
from processo_seletivo.shared.api.problems import DomainError

#: O código da recusa por ato anterior sem sucessor. Nomeado pela mesma razão de `CASO_PENDENTE`:
#: o andamento do Edital o reconhece, e o converte no impedimento da Etapa.
CADEIA_SEM_SUCESSOR = "ato_anterior_precisa_de_sucessor"

PUBLICACAO_DAS_INSCRICOES = "publicacao_das_inscricoes"
RELACAO_E_SORTEIO = "relacao_e_sorteio"
AVALIACAO = "avaliacao"
RESULTADO = "resultado"
RECURSO = "recurso"
CLASSIFICACAO = "classificacao"
OCUPACAO = "ocupacao"
CONVOCACAO = "convocacao"
PUBLICACAO_POSTERIOR = "publicacao_posterior"

_ORDEM = {
    PUBLICACAO_DAS_INSCRICOES: 0,
    RELACAO_E_SORTEIO: 1,
    AVALIACAO: 2,
    RESULTADO: 3,
    RECURSO: 4,
    CLASSIFICACAO: 5,
    OCUPACAO: 6,
    CONVOCACAO: 7,
    PUBLICACAO_POSTERIOR: 8,
}


def publicacoes_das_inscricoes(
    edital, *, instante=None, substituidas=None, incluir_sem_itens=False
):
    """Publicações históricas cuja participação pede correção/sucessora."""
    atual = aferir(edital_id=edital.pk, instante=instante or timezone.now())
    consulta = PublicacaoDasInscricoes.objects.filter(edital=edital)
    if substituidas is not None:
        alcance = Q(itens__inscricao_id__in=substituidas)
        if incluir_sem_itens:
            # Publicações reais têm itens; na auditoria integral, um ato legado ou incompleto ainda
            # precisa ficar detectável porque a assinatura prova a divergência.
            alcance |= Q(itens__isnull=True)
        consulta = consulta.filter(alcance).distinct()
    candidatas = (
        consulta.filter(sucessoras__isnull=True)
        .exclude(assinatura_da_participacao="")
        .exclude(assinatura_da_participacao=atual.assinatura)
        .order_by("publicado_em", "id")
    )
    return [publicacao for publicacao in candidatas if not _mesma_participacao(publicacao, atual)]


def _mesma_participacao(publicacao, atual):
    """A assinatura mudou, mas a participação é a mesma? (225, FR-12730)

    **A assinatura leva a versão do Edital, e toda Retificação cria uma.** Sozinha, ela fazia uma
    prorrogação de cronograma exigir a republicação das inscrições e parar as Etapas. O que o ato
    guarda basta para responder sem ela: quem estava nele e sob quais decisões. Os efeitos não se
    comparam à parte porque saem só das decisões, que não mudam; a norma que os afeta (o teto por
    candidato, FR-8454) devolve o caso à pendência, e por isso pendência é divergência.

    A situação do item não serve: a relação de recebidas não diz quem foi substituído (FR-8455), e o
    resultado que o item cita muda por recurso, que tem caminho próprio.
    """
    if atual.casos_pendentes:
        return False
    if set(publicacao.decisoes_de_cpf) != {str(item) for item in atual.decisoes_aplicadas}:
        return False
    publicadas = publicacao.itens.values_list("inscricao_id", flat=True)
    return set(publicadas) == set(atual.inscricoes_do_recorte)


def ha_ato_divergente(edital, *, instante=None):
    return bool(publicacoes_das_inscricoes(edital, instante=instante))


def matriz(edital, *, instante=None, substituidas=None):
    """Cadeias vigentes que ainda citam inscrição hoje substituída.

    A leitura não altera atos nem escolhe sucessor; apenas nomeia onde o comando próprio de cada
    domínio precisa produzir correção antes de novo efeito a jusante (FR-8457).
    """
    auditoria_integral = substituidas is None
    if auditoria_integral:
        afericao = aferir(edital_id=edital.pk, instante=instante or timezone.now())
        substituidas = {
            *afericao.inscricoes_substituidas,
            *afericao.inscricoes_sem_efeito,
        }
    else:
        substituidas = set(substituidas)
    if not substituidas:
        return {}

    from processo_seletivo.classificacao.models import AtoDeOrdenacao
    from processo_seletivo.convocacao.models import Convocacao
    from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao
    from processo_seletivo.resultados.models import ResultadoEtapa
    from processo_seletivo.sorteios.models import RelacaoDeHabilitados

    return {
        "publicacao_das_inscricoes": [
            item.pk
            for item in publicacoes_das_inscricoes(
                edital,
                substituidas=substituidas,
                incluir_sem_itens=auditoria_integral,
            )
        ],
        "relacao_e_sorteio": list(
            RelacaoDeHabilitados.objects.filter(
                edital=edital,
                sucessoras__isnull=True,
                participantes__inscricao_id__in=substituidas,
            )
            .distinct()
            .values_list("pk", flat=True)
        ),
        "resultado": list(
            ResultadoEtapa.vigentes.filter(
                edital=edital, inscricao_id__in=substituidas
            ).values_list("pk", flat=True)
        ),
        "classificacao": list(
            AtoDeOrdenacao.objects.filter(
                edital=edital,
                sucessores__isnull=True,
                posicoes__inscricao_id__in=substituidas,
            )
            .distinct()
            .values_list("pk", flat=True)
        ),
        "ocupacao": list(
            ApuracaoDeOcupacao.objects.filter(
                edital=edital,
                sucessoras__isnull=True,
                ato__posicoes__inscricao_id__in=substituidas,
            )
            .distinct()
            .values_list("pk", flat=True)
        ),
        "convocacao": list(
            Convocacao.objects.filter(
                edital=edital,
                sucessoras__isnull=True,
                inscricao_id__in=substituidas,
            ).values_list("pk", flat=True)
        ),
    }


def cadeias_divergentes(edital, *, instante=None, substituidas=None):
    return {
        nome: ids
        for nome, ids in matriz(edital, instante=instante, substituidas=substituidas).items()
        if ids
    }


def exigir_cadeias_corrigidas(edital, *, instante, cadeia, corrige_cadeia=False, substituidas=None):
    """Impede efeito a jusante sem transformar o gate em mecanismo de correção.

    A cadeia que está emitindo o próprio sucessor pode ler o ato divergente; cadeias anteriores
    continuam obrigatórias. Cadeias posteriores não impedem a correção de uma anterior, pois isso
    criaria um ciclo sem saída (FR-8457).
    """
    limite = _ORDEM[cadeia]
    divergentes = cadeias_divergentes(edital, instante=instante, substituidas=substituidas)
    impeditivas = {
        nome: ids
        for nome, ids in divergentes.items()
        if _ORDEM[nome] < limite or (_ORDEM[nome] == limite and not corrige_cadeia)
    }
    if impeditivas:
        nomes = ", ".join(sorted(impeditivas))
        raise DomainError(
            CADEIA_SEM_SUCESSOR,
            "Existe ato anterior incompatível com a participação vigente. "
            f"Emita a correção sucessora antes de prosseguir ({nomes}).",
            409,
        )
