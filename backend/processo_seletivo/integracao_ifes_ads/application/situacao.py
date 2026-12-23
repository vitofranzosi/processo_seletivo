"""A situação do envio, para a operação (210, FR-11424).

**Sem dado pessoal**: identificadores, tipos, estados, códigos e instantes. É o que a operação
precisa para saber se há algo a fazer, e o que ela leva a um chamado sem expor ninguém.
"""

from dataclasses import dataclass

from django.utils import timezone

from processo_seletivo.integracao_ifes_ads.application import consultas
from processo_seletivo.integracao_ifes_ads.domain import estado as estado_
from processo_seletivo.integracao_ifes_ads.domain import nomes
from processo_seletivo.integracao_ifes_ads.models import ResultadoDaEntrega, TentativaDeEntrega


@dataclass(frozen=True)
class Situacao:
    totais: dict
    pendente_mais_antigo: dict | None
    falhas_definitivas: list


def _estado(linha, agora):
    if not linha["tem_tentativa"]:
        return nomes.NOVO
    tentativa = estado_.Tentativa(
        numero=0,
        iniciada_em=None,
        resultado=linha["ultimo_resultado"],
        registrado_em=linha["ultimo_registro"],
        proxima_em=linha["proxima_em"],
    )
    return estado_.estado([tentativa], liberado_em=linha["liberado_em"], agora=agora)


def situacao(*, agora=None, ultimas=10):
    agora = agora or timezone.now()
    totais = {}
    for linha in consultas.anotados().values(
        "tipo", "tem_tentativa", "ultimo_resultado", "ultimo_registro", "proxima_em", "liberado_em"
    ):
        por_tipo = totais.setdefault(linha["tipo"], {})
        chave = _estado(linha, agora)
        por_tipo[chave] = por_tipo.get(chave, 0) + 1

    mais_antigo = None
    pendente = consultas.pendentes().first()
    if pendente is not None:
        mais_antigo = {
            "id_evento": str(pendente.id_evento),
            "tipo": pendente.tipo,
            "ocorrido_em": pendente.ocorrido_em,
            "pendente_desde": pendente.pendente_desde,
            "tentativas": TentativaDeEntrega.objects.filter(evento=pendente).count(),
            "ultimo_resultado": pendente.ultimo_resultado or "",
        }

    em_falha = set(consultas.em_falha_definitiva().values_list("id_evento", flat=True))
    falhas = [
        {
            "id_evento": str(resultado.tentativa.evento_id),
            "tipo": resultado.tentativa.evento.tipo,
            "resultado": resultado.resultado,
            "codigo_http": resultado.codigo_http,
            "codigo_erro": resultado.codigo_erro,
            "registrado_em": resultado.registrado_em,
            "ainda_em_falha": resultado.tentativa.evento_id in em_falha,
        }
        for resultado in ResultadoDaEntrega.objects.filter(resultado__in=nomes.DEFINITIVAS)
        .select_related("tentativa__evento")
        .order_by("-registrado_em", "-id")[:ultimas]
    ]
    return Situacao(totais=totais, pendente_mais_antigo=mais_antigo, falhas_definitivas=falhas)


__all__ = ["Situacao", "situacao"]
