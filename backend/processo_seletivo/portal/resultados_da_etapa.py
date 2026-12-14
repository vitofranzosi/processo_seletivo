from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_safe

from processo_seletivo.divulgacao.application.etapas import (
    DESFECHOS,
    PRAZO_DA_CORRECAO,
    janela_de_recurso,
)
from processo_seletivo.divulgacao.models import PublicacaoDaEtapa


def _ato(publicacao_id):
    return get_object_or_404(
        PublicacaoDaEtapa.objects.select_related("versao", "edital"), pk=publicacao_id
    )


@require_safe
def resultado(request, publicacao_id):
    ato = _ato(publicacao_id)
    # A versão que o ato cita sempre tem a Etapa — `preparar` a leu ali —, mas o `next` sem padrão
    # transformaria um conteúdo inesperado em erro 500 numa página pública. Sem a Etapa, a página
    # sai sem o nome dela, e a lista publicada continua legível.
    etapa = next(
        (
            item
            for item in ato.versao.content.get("stages") or []
            if str(item.get("id")) == str(ato.etapa_id)
        ),
        {},
    )
    return render(
        request,
        "portal/resultado_da_etapa.html",
        {
            "ato": ato,
            "etapa": etapa,
            # O prazo como o candidato o terá (FR-8705): do início do período publicado, ou da
            # publicação atrasada, até o fim efetivo — a mesma conta da interposição.
            "recurso_abre": janela_de_recurso(ato)[0] if ato.recurso_ate else None,
            "prazo_da_correcao": PRAZO_DA_CORRECAO,
            "linhas": [
                (linha, DESFECHOS[linha.desfecho])
                for linha in ato.linhas.order_by("perfil", "protocolo")
            ],
            "historico": PublicacaoDaEtapa.objects.filter(
                edital=ato.edital, etapa_id=ato.etapa_id
            ).order_by("-publicado_em", "-id"),
        },
    )


@require_safe
def documento(request, publicacao_id):
    ato = _ato(publicacao_id)
    resposta = HttpResponse(bytes(ato.documento), content_type="application/pdf")
    resposta["Content-Disposition"] = f'inline; filename="resultado-etapa-{ato.pk}.pdf"'
    return resposta
