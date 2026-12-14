"""A mesma referência de verificação para a ordem, sua publicação e a chamada."""

from processo_seletivo.classificacao.domain.universo import por_identidade
from processo_seletivo.divulgacao.models import DesfechoPublicadoDaEtapa, PublicacaoDaEtapa
from processo_seletivo.editais.domain.marcos import marco_ordena_por_sorteio, metodo_que_governa
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.resultados.domain import efeito
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError

#: As duas recusas de quem depende da definitiva da Etapa (FR-8708). Quem emite as recebe como
#: recusa; quem só lê o estado do marco — a publicabilidade, a ocupação — as lê como impedimento ou
#: obsolescência, e por isso o conjunto é dito uma vez.
CODIGOS_DA_DEFINITIVA_DA_ETAPA = frozenset(
    {"definitiva_da_etapa_pendente", "definitiva_da_etapa_desatualizada"}
)


def definitivas_do_recorte(edital, conteudo, perfil_id, marco_id, lista_id):
    etapas = {str(item["id"]): item for item in conteudo.get("stages") or []}
    if not any(item.get("ownResultPublication") for item in etapas.values()):
        return {}
    perfil = por_identidade(conteudo.get("profiles"), perfil_id) or {}
    marco = por_identidade(perfil.get("classificationMilestones"), marco_id)
    if marco_ordena_por_sorteio(conteudo, perfil_id=perfil_id, marco_id=marco_id):
        metodo = metodo_que_governa(conteudo, perfil_id=perfil_id, marco_id=marco_id) or {}
        marco = {"stages": [metodo["qualifyingStageId"]]} if metodo.get("qualifyingStageId") else {}
    ampla = not lista_id or str(lista_id) == str(perfil.get("generalCompetitionModalityId"))
    modalidades = {
        str(item["id"]): item["code"]
        for item in perfil.get("competitionModalities") or []
        if ampla or str(item["id"]) == str(lista_id)
    }
    codigos = set(modalidades.values())
    condicionantes = [
        (identidade, etapas[identidade])
        for identidade in efeito.etapas_lidas_pelo_marco(marco, etapas)
        if identidade in etapas
        and etapas[identidade].get("ownResultPublication")
        and codigos.intersection(etapas[identidade].get("modalityCodes") or [])
        and (
            not ampla
            or efeito.ELIMINA
            in (
                efeito.efeito_desfavoravel(etapas[identidade]),
                efeito.efeito_da_ausencia(etapas[identidade]),
            )
        )
    ]
    if not condicionantes:
        return {}
    com_inscricoes = {
        modalidades[str(identidade)]
        for identidade in Inscricao.objects.filter(
            edital=edital,
            profile_id=perfil_id,
            modality_id__in=modalidades,
            status=Inscricao.Status.SUBMETIDA,
        )
        .values_list("modality_id", flat=True)
        .distinct()
    }
    condicionantes = [
        (identidade, etapa)
        for identidade, etapa in condicionantes
        if com_inscricoes.intersection(etapa.get("modalityCodes") or [])
    ]
    if not condicionantes:
        return {}
    vigentes = {
        str(ato.etapa_id): str(ato.pk)
        for ato in PublicacaoDaEtapa.objects.filter(
            edital=edital,
            etapa_id__in=[identidade for identidade, _ in condicionantes],
            natureza=PublicacaoDaEtapa.Natureza.DEFINITIVA,
            sucessora__isnull=True,
        )
    }
    for identidade, etapa in condicionantes:
        if identidade not in vigentes:
            raise DomainError(
                "definitiva_da_etapa_pendente",
                f"Aguarde o resultado definitivo de {etapa['name']}.",
                409,
            )
    for identidade, publicacao in vigentes.items():
        linhas = DesfechoPublicadoDaEtapa.objects.filter(
            publicacao_id=publicacao, inscricao__profile_id=perfil_id
        )
        resultados = ResultadoEtapa.vigentes.filter(
            edital=edital, etapa_id=identidade, inscricao__profile_id=perfil_id
        )
        if not ampla:
            resultados = resultados.filter(inscricao__modality_id=lista_id)
            linhas = linhas.filter(inscricao__modality_id=lista_id)
        congelados = set(linhas.values_list("resultado_id", flat=True))
        if congelados != set(resultados.values_list("pk", flat=True)):
            raise DomainError(
                "definitiva_da_etapa_desatualizada",
                f"Confira e corrija o resultado definitivo de {etapas[identidade]['name']}.",
                409,
            )
    return vigentes


def definitivas_da_relacao(edital, conteudo, relacao):
    definitivas = definitivas_do_recorte(
        edital, conteudo, relacao.perfil_id, relacao.marco_id, relacao.lista_id
    )
    if (
        definitivas
        and PublicacaoDaEtapa.objects.filter(
            pk__in=definitivas.values(), publicado_em__gt=relacao.publicada_em
        ).exists()
    ):
        raise DomainError(
            "definitiva_da_relacao_superada",
            "Publique nova relação de habilitados com o resultado definitivo da verificação.",
            409,
        )
    return definitivas


def conferir_base_da_ordem(edital, ato, conteudo):
    vigentes = definitivas_do_recorte(edital, conteudo, ato.perfil_id, ato.marco_id, ato.lista_id)
    if vigentes != ato.universo.get("publicacoesDefinitivasDasEtapas", {}):
        raise DomainError(
            "definitiva_da_etapa_superada",
            "Emita uma nova ordem com os resultados definitivos vigentes das etapas.",
            409,
        )
