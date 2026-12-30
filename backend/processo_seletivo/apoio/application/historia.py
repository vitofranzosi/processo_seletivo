"""O que a instituição fez, na história da pessoa (247, FR-14940).

**Só o que a pessoa já pode ver no portal**: cada ato sai da linha que o publicou a ela, e o que
ainda não foi publicado, ou só interessa à gestão, não aparece. O nome da lista reservada sai
trocado, como no cartão (FR-14923).
"""

from processo_seletivo.apoio.domain import exposicao

_CONFERENCIA = {
    "CONFORME": "Conferiu um documento da convocação",
    "PENDENTE": "Devolveu um documento da convocação",
}


def da_instituicao(inscricoes, conteudos, evento):
    """Os atos sobre estas inscrições; `evento` recebe `(quando, título, edital, detalhe)`.

    Em número fixo de consultas, qualquer que seja o número de inscrições.
    """
    editais = {i.pk: i.edital for i in inscricoes}
    if not editais:
        return []
    nomes = {i.pk: exposicao.nomes_reservados(conteudos.get(i.edital_id)) for i in inscricoes}

    def dito(inscricao_id, quando, titulo, detalhe=""):
        trocar = nomes[inscricao_id]
        return evento(
            quando,
            exposicao.sem_os_nomes(titulo, trocar),
            editais[inscricao_id],
            exposicao.sem_os_nomes(detalhe, trocar),
        )

    ids = list(editais)
    reservadas = {
        lista for conteudo in conteudos.values() for lista in exposicao.listas_reservadas(conteudo)
    }
    return [
        *_dos_resultados(ids, dito, reservadas),
        *_das_etapas(ids, dito),
        *_das_inscricoes(ids, dito),
        *_dos_recursos(ids, dito),
        *_das_convocacoes(ids, dito),
    ]


def _dos_resultados(ids, dito, reservadas):
    import json

    from processo_seletivo.divulgacao.domain.conteudo import nome_da_lista
    from processo_seletivo.divulgacao.models import SituacaoDivulgada

    for linha in SituacaoDivulgada.objects.filter(inscricao__in=ids).select_related("publicacao"):
        cabecalho = (
            json.loads(bytes(linha.publicacao.conteudo_publico).decode("utf-8")).get("cabecalho")
            or {}
        )
        lista = nome_da_lista(cabecalho)
        if str(linha.publicacao.lista_id) in reservadas:
            lista = "Lista reservada"
        classificada = linha.situacao == SituacaoDivulgada.Situacao.CLASSIFICADA
        yield dito(
            linha.inscricao_id,
            linha.publicacao.publicado_em,
            f"Publicou o {linha.publicacao.get_natureza_display().lower()} de "
            f"{cabecalho.get('marco') or 'classificação'}",
            f"{lista}: {f'{linha.posicao}º lugar' if classificada else 'sem posição'}.",
        )


def _das_etapas(ids, dito):
    from processo_seletivo.divulgacao.models import DesfechoPublicadoDaEtapa

    for linha in DesfechoPublicadoDaEtapa.objects.filter(inscricao__in=ids).select_related(
        "publicacao"
    ):
        ato = linha.publicacao
        yield dito(
            linha.inscricao_id,
            ato.publicado_em,
            f"Publicou o {ato.get_natureza_display().lower()} de uma etapa",
        )


def _das_inscricoes(ids, dito):
    from processo_seletivo.divulgacao.models import InscricaoNaPublicacao

    for item in InscricaoNaPublicacao.objects.filter(inscricao__in=ids).select_related(
        "publicacao"
    ):
        titulo = item.publicacao.get_natureza_display()
        yield dito(
            item.inscricao_id,
            item.publicacao.publicado_em,
            f"Publicou: {titulo[:1].lower()}{titulo[1:]}",
            f"{item.get_situacao_display()}.",
        )


def _dos_recursos(ids, dito):
    from processo_seletivo.recursos.models import Recurso

    for recurso in Recurso.objects.filter(inscricao__in=ids).prefetch_related("juizos", "decisoes"):
        protocolo = f"Protocolo {recurso.protocolo}."
        for juizo in recurso.juizos.all():
            titulo = "Admitiu o recurso" if juizo.admitido else "Não admitiu o recurso"
            yield dito(recurso.inscricao_id, juizo.decidido_em, titulo, protocolo)
        for decisao in recurso.decisoes.all():
            yield dito(recurso.inscricao_id, decisao.decidido_em, "Decidiu o recurso", protocolo)


def _das_convocacoes(ids, dito):
    """Só as que o portal já mostra à pessoa: a chamada por publicação espera a publicação (125)."""
    from django.utils import timezone

    from processo_seletivo.convocacao.application.selectors import visiveis_ao_candidato
    from processo_seletivo.convocacao.models import (
        ConferenciaDeDocumento,
        Convocacao,
        RenunciaSemEfeito,
    )

    convocacoes = list(
        Convocacao.objects.filter(inscricao__in=ids).prefetch_related(
            "comunicacoes", "desfechos__revisoes"
        )
    )
    visiveis = visiveis_ao_candidato(convocacoes)
    for convocacao in convocacoes:
        if convocacao.id not in visiveis:
            continue
        prazo = (
            f" Prazo até {timezone.localtime(convocacao.vencimento):%d/%m/%Y às %Hh%M}."
            if convocacao.vencimento
            else ""
        )
        yield dito(
            convocacao.inscricao_id,
            convocacao.criado_em,
            "Corrigiu a convocação" if convocacao.convocacao_anterior_id else "Convocou a pessoa",
            f"{convocacao.chamada}ª chamada.{prazo}",
        )
        for desfecho in convocacao.desfechos.all():
            yield dito(
                convocacao.inscricao_id,
                desfecho.registrado_em,
                f"Registrou o resultado da convocação: {_do_desfecho(desfecho)}",
            )
            # Sem isto, a história diria "não atendida" e o cartão, "Convocado" (212).
            for revisao in desfecho.revisoes.all():
                if revisao.decisao == revisao.Decisao.SEM_EFEITO:
                    yield dito(
                        convocacao.inscricao_id,
                        revisao.registrada_em,
                        "Tornou sem efeito o não atendimento",
                    )
    if not visiveis:
        return
    # A lista de documentos é da raiz da chamada, e a correção da convocação não a muda. Só as das
    # chamadas que a pessoa já vê: a outra, conferida antes da publicação, anunciaria o ato.
    por_id = {c.id: c for c in convocacoes}
    raizes = set()
    for vista in visiveis:
        atual = por_id[vista]
        while atual.convocacao_anterior_id in por_id:
            atual = por_id[atual.convocacao_anterior_id]
        raizes.add(atual.id)
    for conferencia in ConferenciaDeDocumento.objects.filter(
        item__chamada__in=raizes, resultado__in=_CONFERENCIA
    ).select_related("item"):
        yield dito(
            conferencia.item.inscricao_id,
            conferencia.conferido_em,
            _CONFERENCIA[conferencia.resultado],
            conferencia.motivo if conferencia.resultado == "PENDENTE" else "",
        )
    for decisao in RenunciaSemEfeito.objects.filter(renuncia__inscricao__in=ids).select_related(
        "renuncia"
    ):
        yield dito(
            decisao.renuncia.inscricao_id, decisao.decidida_em, "Tornou a renúncia sem efeito"
        )


def _do_desfecho(desfecho):
    from processo_seletivo.portal.situacao import DESFECHOS

    rotulo = DESFECHOS.get(desfecho.especie, desfecho.get_especie_display())
    return f"{rotulo[:1].lower()}{rotulo[1:]}"


__all__ = ["da_instituicao"]
