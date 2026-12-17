"""Revisão por decisão sucessora; o ato anterior nunca é alterado (182).

Sem prazo de revisão desde a `193` (FR-9531, D-001): todo pedido registrado depois da decisão
vigente é processado, e enquanto não for, o caso pende. Saíram a tempestividade e a admissão
excepcional do pedido tardio, que existiam só porque havia prazo.
"""

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao as aplicacao_da_decisao
from processo_seletivo.coincidencias.application.avisos import REVISAO
from processo_seletivo.coincidencias.application.avisos import preparar as preparar_aviso
from processo_seletivo.coincidencias.application.participacao import exigir_caso_vigente
from processo_seletivo.coincidencias.domain.autorizacao import pode_decidir
from processo_seletivo.coincidencias.models import (
    ConclusaoDaIdentidade,
    DecisaoDeCpfCoincidente,
    EfeitoDaInscricao,
    ManifestacaoDoCaso,
)
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.shared.api.problems import DomainError


@transaction.atomic
def confirmar(
    *,
    ator,
    caso,
    manifestacao,
    previa,
    fundamentacao,
    evidencia_ids=(),
    documento_ids=(),
    consulta_ids=(),
    manifestacao_ids=(),
):
    ProcessoSeletivo.objects.select_for_update().get(pk=caso.edital.processo_id)
    caso = type(caso).objects.select_for_update().select_related("edital__processo").get(pk=caso.pk)
    if pode_decidir(ator, caso.edital) is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    exigir_caso_vigente(aplicacao_da_decisao._universo(caso))
    anterior = (
        DecisaoDeCpfCoincidente.objects.filter(caso=caso, sucessora__isnull=True)
        .select_related("versao_consolidada")
        .first()
    )
    if anterior is None:
        raise DomainError("review_without_decision", "O caso ainda não possui decisão.", 409)
    manifestacao = ManifestacaoDoCaso.objects.get(
        pk=manifestacao.pk, caso=caso, natureza=ManifestacaoDoCaso.Natureza.REVISAO
    )
    fundamento = (fundamentacao or "").strip()
    if not fundamento:
        raise DomainError("decision_reason_required", "Informe a fundamentação da revisão.", 422)
    universo = aplicacao_da_decisao._universo(caso)
    assinatura = aplicacao_da_decisao.validar_integridade_da_previa(
        caso=caso,
        previa=previa,
        universo=universo,
        fundamentacao=fundamento,
    )
    agora = timezone.now()
    nova = DecisaoDeCpfCoincidente.objects.create(
        caso=caso,
        antecessora=anterior,
        natureza=DecisaoDeCpfCoincidente.Natureza.REVISAO,
        revisao_do_caso=caso.revisao,
        assinatura_do_universo=assinatura,
        versao_consolidada=anterior.versao_consolidada,
        fundamentacao=fundamento,
        decidida_por=ator.subject,
        decidida_em=agora,
    )
    ConclusaoDaIdentidade.objects.bulk_create(
        [ConclusaoDaIdentidade(decisao=nova, **item) for item in previa.conclusoes]
    )
    EfeitoDaInscricao.objects.bulk_create(
        [
            EfeitoDaInscricao(
                decisao=nova,
                inscricao=item.inscricao,
                efeito=item.efeito,
                razao=item.razao,
                ordem=item.ordem,
                substituida_por=item.substituida_por,
            )
            for item in previa.efeitos
        ]
    )
    aplicacao_da_decisao._gravar_evidencias(
        nova,
        caso,
        evidencia_ids=evidencia_ids,
        documento_ids=documento_ids,
        consulta_ids=consulta_ids,
        manifestacao_ids={*manifestacao_ids, manifestacao.pk},
    )
    type(caso).objects.filter(pk=caso.pk).update(revisao=F("revisao") + 1, alterado_em=agora)
    preparar_aviso(
        caso=caso,
        evento=REVISAO,
        solicitado_por=ator.subject,
        solicitado_em=agora,
    )
    return nova
