"""Comunicação individual e neutra dos casos de CPF coincidente (182, FR-8460 a FR-8464).

Sem canal próprio nem prazo de revisão desde a `193` (FR-9550, FR-9551): o candidato é orientado
ao atendimento que o Edital já informa.
"""

from uuid import uuid4

from django.db import transaction

from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso
from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
from processo_seletivo.identidade.application.endereco import enderecos_das_inscricoes
from processo_seletivo.inscricoes.models import Inscricao

SOLICITACAO = "SOLICITACAO_DE_EVIDENCIA"
DECISAO = "DECISAO"
REVISAO = "REVISAO"
EVENTOS = (SOLICITACAO, DECISAO, REVISAO)
ROTULOS_DOS_EVENTOS = {
    SOLICITACAO: "Abertura do caso",
    DECISAO: "Decisão",
    REVISAO: "Revisão",
}


def _texto(evento):
    if evento == SOLICITACAO:
        return (
            "Acompanhamento da sua inscrição",
            "Há uma atualização relacionada à sua inscrição. Acesse normalmente a Área do "
            "Candidato com o código enviado ao seu e-mail e consulte se há alguma ação, o prazo "
            "e as orientações. Esta mensagem não substitui o Edital. Em caso de dúvida, procure "
            "o atendimento informado no Edital.",
        )
    if evento == REVISAO:
        return (
            "Revisão da sua inscrição",
            "A revisão relacionada à sua inscrição foi analisada. Acesse normalmente a Área do "
            "Candidato para consultar somente o efeito aplicável a você.",
        )
    return (
        "Decisão sobre sua inscrição",
        "Há uma decisão relacionada à sua inscrição. Acesse normalmente a Área do Candidato para "
        "consultar somente o efeito aplicável a você. Para pedir revisão, procure o atendimento "
        "informado no Edital.",
    )


@transaction.atomic
def preparar(*, caso, evento, solicitado_por, solicitado_em, correlation_id=""):
    """Prepara uma vez por caso/evento e congela somente endereços das próprias identidades."""
    if evento not in EVENTOS:
        raise ValueError("evento de coincidência desconhecido")
    caso = CasoDeCpfCoincidente.objects.select_for_update().get(pk=caso.pk)
    existente = Aviso.objects.filter(
        caso_de_cpf=caso, evento_da_coincidencia=evento, aviso_anterior__isnull=True
    ).first()
    if existente is None:
        assunto, corpo = _texto(evento)
        aviso = Aviso.objects.create(
            edital=caso.edital,
            institution_scope=caso.edital.processo.institution_scope,
            origem=nomes.COINCIDENCIA,
            motivo=nomes.PRIMEIRO_AVISO,
            caso_de_cpf=caso,
            evento_da_coincidencia=evento,
            assunto=assunto,
            corpo=corpo,
            solicitado_por=solicitado_por,
            solicitado_em=solicitado_em,
            idempotency_key=f"cpf:{caso.pk}:{evento}",
            correlation_id=correlation_id,
        )
    else:
        aviso = existente
    por_identidade = {}
    universo = Inscricao.objects.filter(
        edital=caso.edital,
        cpf_normalizado=caso.cpf_normalizado,
        status=Inscricao.Status.SUBMETIDA,
    ).order_by("identity_subject", "-submitted_at", "-protocolo", "-id")
    for inscricao in universo:
        por_identidade.setdefault(inscricao.identity_subject, inscricao)
    existentes = set(aviso.destinatarios.values_list("inscricao__identity_subject", flat=True))
    # O principal de cada conta, como em todo aviso (237, FR-13912): o e-mail gravado na inscrição
    # pode já ter saído dela.
    enderecos = enderecos_das_inscricoes(por_identidade.values())
    DestinatarioDoAviso.objects.bulk_create(
        [
            DestinatarioDoAviso(
                aviso=aviso,
                inscricao=inscricao,
                elegibilidade=nomes.ELEGIVEL,
                endereco=enderecos[inscricao.id],
            )
            for inscricao in por_identidade.values()
            if inscricao.identity_subject not in existentes
        ],
        ignore_conflicts=True,
    )
    return aviso


def entregas_do_caso(caso):
    """Resumo autorizado sem devolver endereço, nome ou conteúdo de mensagem."""
    from django.utils import timezone

    from processo_seletivo.avisos.application.selectors import estados_do_aviso

    linhas = []
    avisos = (
        Aviso.objects.filter(caso_de_cpf=caso)
        .prefetch_related("reenvios")
        .order_by("solicitado_em")
    )
    alcancados = {
        nomes.ESTADO_FALHA_DEFINITIVA,
        nomes.ESTADO_INDETERMINADA,
        nomes.EXPIRADA_SEM_ENVIO,
        nomes.INTERROMPIDO_ANTES_DO_ENVIO,
    }
    for aviso in avisos:
        estados = estados_do_aviso(aviso, agora=timezone.now())
        pode_reenviar = not aviso.reenvios.exists() and any(
            estado in alcancados for _destinatario, estado, _tentativas in estados
        )
        oferecer_reenvio = pode_reenviar
        for destinatario, estado, _tentativas in estados:
            linhas.append(
                {
                    "aviso": aviso,
                    "evento": aviso.evento_da_coincidencia,
                    "rotulo_evento": ROTULOS_DOS_EVENTOS[aviso.evento_da_coincidencia],
                    "identidade": destinatario.inscricao.identity_subject,
                    "estado": nomes.ROTULO_DO_ESTADO[estado],
                    "pode_reenviar": oferecer_reenvio,
                    "chave_idempotencia": uuid4().hex,
                }
            )
            oferecer_reenvio = False
    return linhas


@transaction.atomic
def reenviar(*, ator, aviso, solicitado_em, justificativa, idempotency_key):
    """Cria aviso filho somente para falhas/indeterminações, sob trava do caso."""
    from processo_seletivo.avisos.application.selectors import estados_do_aviso
    from processo_seletivo.coincidencias.application.instrucao import exigir_analise

    caso = CasoDeCpfCoincidente.objects.select_for_update().get(pk=aviso.caso_de_cpf_id)
    exigir_analise(ator, caso)
    existente = Aviso.objects.filter(caso_de_cpf=caso, idempotency_key=idempotency_key).first()
    if existente is not None:
        return existente
    sucessor = aviso.reenvios.order_by("solicitado_em", "id").last()
    if sucessor is not None:
        return sucessor
    motivo = (justificativa or "").strip()
    if not motivo:
        raise ValueError("o reenvio exige justificativa")
    alcancados = {
        nomes.ESTADO_FALHA_DEFINITIVA,
        nomes.ESTADO_INDETERMINADA,
        nomes.EXPIRADA_SEM_ENVIO,
        nomes.INTERROMPIDO_ANTES_DO_ENVIO,
    }
    destinatarios = [
        destinatario
        for destinatario, estado, _ in estados_do_aviso(aviso, agora=solicitado_em)
        if estado in alcancados
    ]
    if not destinatarios:
        return aviso
    novo = Aviso.objects.create(
        edital=aviso.edital,
        institution_scope=aviso.institution_scope,
        origem=nomes.COINCIDENCIA,
        motivo=nomes.REENVIO_JUSTIFICADO,
        aviso_anterior=aviso,
        justificativa=motivo,
        caso_de_cpf=caso,
        evento_da_coincidencia=aviso.evento_da_coincidencia,
        assunto=aviso.assunto,
        corpo=aviso.corpo,
        solicitado_por=ator.subject,
        solicitado_em=solicitado_em,
        idempotency_key=idempotency_key,
        correlation_id=aviso.correlation_id,
    )
    DestinatarioDoAviso.objects.bulk_create(
        [
            DestinatarioDoAviso(
                aviso=novo,
                inscricao=item.inscricao,
                elegibilidade=item.elegibilidade,
                endereco=item.endereco,
            )
            for item in destinatarios
        ]
    )
    return novo
