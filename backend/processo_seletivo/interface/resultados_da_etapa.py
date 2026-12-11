from uuid import uuid4

from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.divulgacao.application import etapas
from processo_seletivo.interface import identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada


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
            return redirect("portal:resultado-da-etapa", publicacao_id=ato.pk)
    except DomainError as recusa:
        erro, status = str(recusa.detail), recusa.status
    try:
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
            },
            status=status,
        )
    )
