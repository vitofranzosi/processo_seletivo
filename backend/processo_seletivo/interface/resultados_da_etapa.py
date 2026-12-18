from uuid import uuid4

from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.divulgacao.application import etapas
from processo_seletivo.interface import andamento, continuidade, identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

#: "Entenda o ato", como nas outras publicações (198, FR-10011). Fica aqui, e não nos conceitos do
#: Centro: lá o conceito também renomearia a providência no Centro e em Minhas atividades, e o nome
#: dela ("Publicar o resultado preliminar de …") é o que a pessoa segue até esta tela.
ENTENDA_O_ATO = {
    "porque": "Algumas Etapas têm o resultado publicado em ato próprio, antes da classificação, "
    "como a verificação da autodeclaração: quem participou sabe o desfecho, e pode recorrer dele.",
    "ao_confirmar": "O resultado preliminar abre o prazo de recurso do Cronograma; o definitivo "
    "fecha a Etapa. Publicado não se corrige: corrige-se por nova publicação, com motivo público.",
}


def _publicada_agora(edital, etapa_id, publicacao_id):
    """A publicação que o ato acabou de gravar, para o retorno; `None` se não for desta Etapa."""
    from processo_seletivo.divulgacao.models import PublicacaoDaEtapa

    try:
        return PublicacaoDaEtapa.objects.filter(
            pk=publicacao_id, edital=edital, etapa_id=etapa_id
        ).first()
    except (ValueError, ValidationError):
        return None


def _nome_da_etapa(edital, etapa_id):
    from processo_seletivo.publicacoes.application.selectors import effective_version

    versao = effective_version(edital_id=edital.pk, at=timezone.now())
    etapas = (versao.content.get("stages") or []) if versao else []
    return next((e.get("name", "") for e in etapas if str(e.get("id")) == str(etapa_id)), "")


@require_http_methods(["GET", "POST"])
def publicar(request, edital_id, etapa_id):
    from processo_seletivo.interface.views import _edital_para_publicar, _escolha_da_autoridade

    ator, edital, _ = _edital_para_publicar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    resposta = request.POST if request.method == "POST" else request.GET
    natureza = resposta.get("natureza") or etapas.PRELIMINAR
    erro = ""
    status = 200
    previa = None
    publicada = (
        _publicada_agora(edital, etapa_id, request.GET["publicada"])
        if request.method == "GET" and request.GET.get("publicada")
        else None
    )
    try:
        if request.method == "POST":
            ato = etapas.publicar(
                actor=ator,
                edital_id=edital.pk,
                etapa_id=etapa_id,
                natureza=natureza,
                autoridade=resposta.get("autoridade", ""),
                assinatura=resposta.get("assinatura", ""),
                chave=resposta.get("chave", ""),
                motivo=resposta.get("motivo", ""),
            )
            # **Na gestão, e não no portal** (198, FR-10000, FR-10011; B4 da auditoria de 17/12).
            # A confirmação levava à página pública, e quem publicou ficava sem a volta ao Edital
            # e sem saber o que vinha depois. O documento público continua a um clique, como link.
            # O identificador vai no endereço, e não na sessão: repetir o envio devolve o mesmo
            # destino, como antes.
            destino = reverse("interface:publicar-resultado-da-etapa", args=[edital.pk, etapa_id])
            return redirect(f"{destino}?publicada={ato.pk}")
    except DomainError as recusa:
        erro, status = str(recusa.detail), recusa.status
    try:
        # Depois de publicar, a tela é o retorno do ato, e não uma prévia nova da mesma natureza,
        # que pareceria pedir a mesma publicação de novo.
        if publicada is None:
            previa = etapas.preparar(edital, etapa_id, natureza, agora=timezone.now())
    except DomainError as recusa:
        erro, status = erro or str(recusa.detail), status if erro else recusa.status
    return marcar_como_privada(
        render(
            request,
            "interface/resultados_da_etapa.html",
            {
                "edital": edital,
                "etapa_id": etapa_id,
                # O nome vem da versão vigente, e não da prévia: com a recusa não há prévia, e o
                # título perdia a Etapa justamente quando a pessoa precisa saber de qual se trata.
                "nome_da_etapa": _nome_da_etapa(edital, etapa_id),
                "erro": erro,
                "natureza": natureza,
                "previa": previa,
                "linhas": [
                    (linha, etapas.DESFECHOS[linha.desfecho])
                    for linha in (previa.linhas if previa else [])
                ],
                "autoridades": _escolha_da_autoridade(edital)["opcoes"],
                "chave": uuid4().hex,
                "entenda": ENTENDA_O_ATO,
                "publicada": publicada,
                # O que vem depois da publicação, e a volta ao Edital (198, FR-10002).
                "em_seguida": continuidade.depois_do_ato(
                    publicada,
                    edital,
                    ator,
                    # O que esta publicação move: o resultado da Etapa, o recurso dele, e o
                    # resultado do marco que espera por ele (R-002 da `198`).
                    naturezas=(andamento.PUBLICAR_ETAPA, andamento.RECURSO, andamento.RESULTADO),
                    frente="sobre o resultado da Etapa",
                ),
            },
            status=status,
        )
    )
