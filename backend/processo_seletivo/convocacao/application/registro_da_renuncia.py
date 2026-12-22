"""O que a comissão faz com a renúncia: registrá-la, ou decidir que ela não tem efeito (208).

**Os dois atos são exclusivos, e o Processo os serializa.** Registrada, a renúncia não se torna sem
efeito: a vaga já se liberou, e outra pessoa pode ter sido chamada para ela. Tornada sem efeito, não
se registra: a convocação voltou como estava. Quem chega segundo lê o que o primeiro fez.

**Nenhum dos dois olha a chave** (FR-11283): ela governa a oferta no portal, e uma renúncia já
confirmada precisa de resposta mesmo depois de desligada.

**Nenhum dos dois convoca nem avisa outra pessoa.** Liberada a vaga, convocar o próximo é outro ato.
"""

from django.utils import timezone

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.comissoes.application import comando_de_comissao
from processo_seletivo.comissoes.application.comissao import identificador
from processo_seletivo.convocacao.application import desfechar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import RenunciaAVaga, RenunciaSemEfeito
from processo_seletivo.publicacoes.infrastructure import humano
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import after_commit

REGISTRAR = "convocacao:registrar-renuncia"
TORNAR_SEM_EFEITO = "CONVOCACAO_RENUNCIA_SEM_EFEITO"


def fundamento_do_registro(renuncia, complemento=""):
    """O fundamento derivado do ato da pessoa, com o complemento de quem registra (FR-11251)."""
    derivado = (
        "Renúncia à vaga confirmada pela pessoa convocada no portal, em "
        f"{humano.instante(timezone.localtime(renuncia.confirmada_em))}, "
        f"protocolo {renuncia.protocolo}."
    )
    complemento = (complemento or "").strip()
    return f"{derivado} {complemento}" if complemento else derivado


def convocacao_do_registro(renuncia):
    """A convocação que o registro nomeia: a vigente da chamada que a página mostrou.

    A correção sucede a convocação e a chamada é a mesma. Se aquela chamada já não está entre as que
    se encerram, vale a primeira das que estão: o ato alcança todas de qualquer modo.
    """
    from processo_seletivo.convocacao.application.documentos import vigente_da_chamada

    inscricao = renuncia.inscricao
    alvos = [
        convocacao
        for convocacao, _ in desfechar.alcancadas_no_perfil(
            edital=inscricao.edital,
            perfil_id=inscricao.profile_id,
            inscricao_id=inscricao.pk,
        )
    ]
    vigente = vigente_da_chamada(renuncia.chamada)
    return next((c for c in alvos if c.id == vigente.id), alvos[0] if alvos else vigente)


def registrar_renuncia(
    *,
    actor,
    processo_id,
    renuncia_id,
    idempotency_key,
    correlation_id,
    complemento="",
    ciencia_do_aceite=False,
    ciencia_da_saida=False,
):
    """Um desfecho por convocação alcançada, cada um citando a renúncia (FR-11232, FR-11251)."""
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=REGISTRAR,
        payload={"renuncia": str(renuncia_id)},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        renuncia = _a_espera_do_processo(ctx.processo, renuncia_id)
        declarado = desfechar.encerrar_no_perfil(
            ctx,
            convocacao_do_registro(renuncia),
            actor=actor,
            fundamento=fundamento_do_registro(renuncia, complemento),
            ciencia_do_aceite=ciencia_do_aceite,
            depois_do_aceite=True,
            ciencia_da_saida=ciencia_da_saida,
            renuncia=renuncia,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
        )
        declarado = {**declarado, "renuncia": renuncia.protocolo}
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


def tornar_sem_efeito(
    *,
    actor,
    processo_id,
    renuncia_id,
    hipotese,
    motivo,
    idempotency_key,
    correlation_id,
    ao_concluir=None,
):
    """A decisão de que a renúncia não vale; a convocação volta como estava (FR-11255, FR-11256).

    `ao_concluir` recebe a decisão **depois do commit**: o aviso à pessoa não pode desfazê-la.
    """
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=TORNAR_SEM_EFEITO,
        payload={"renuncia": str(renuncia_id), "hipotese": (hipotese or "").strip()},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        renuncia = _a_espera_do_processo(ctx.processo, renuncia_id)
        hipotese = (hipotese or "").strip()
        if hipotese not in RenunciaSemEfeito.Hipotese.values:
            raise DomainError(
                nomes.HIPOTESE_INVALIDA,
                "Escolha por que a renúncia não tem efeito.",
                422,
                campo="hipotese",
            )
        texto = (motivo or "").strip()
        if not texto:
            raise DomainError(
                nomes.MOTIVO_OBRIGATORIO,
                "Escreva o motivo da decisão. A pessoa poderá lê-lo no portal.",
                422,
                campo="motivo",
            )
        decisao = RenunciaSemEfeito(
            renuncia=renuncia,
            hipotese=hipotese,
            motivo=texto,
            decidida_por=str(getattr(actor, "subject", actor)),
            decidida_em=ctx.now,
        )
        decisao.save()
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=TORNAR_SEM_EFEITO,
            aggregate=decisao,
            now=ctx.now,
            correlation_id=correlation_id,
            # O motivo fica no ato, e não na trilha: ele pode contar o que a pessoa disse.
            reason=(
                f"Renúncia {renuncia.protocolo} da inscrição {renuncia.inscricao_id} tornada sem "
                f"efeito. Hipótese: {decisao.get_hipotese_display()}."
            ),
            idempotency_key=idempotency_key,
        )
        declarado = {
            "renuncia": renuncia.protocolo,
            "hipotese": hipotese,
            "decididaEm": ctx.now.isoformat(),
        }
        ctx.concluir_sem_resultado(201, declarado)
        if ao_concluir is not None:
            after_commit(lambda: ao_concluir(decisao))
        return declarado


def _a_espera_do_processo(processo, renuncia_id):
    """A renúncia deste Processo que ainda espera resposta — ou a recusa que diz o que já houve.

    Lida **depois** da trava do Processo, que o comando já detém: é ela que põe em fila quem
    registra e quem torna sem efeito.
    """
    renuncia = (
        RenunciaAVaga.objects.filter(
            pk=identificador(renuncia_id), inscricao__edital__processo=processo
        )
        .select_related("inscricao__edital", "chamada", "sem_efeito")
        .prefetch_related("desfechos")
        .first()
    )
    if renuncia is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    if renuncia.desfechos.all():
        raise DomainError(
            nomes.RENUNCIA_JA_REGISTRADA,
            f"A renúncia {renuncia.protocolo} já foi registrada, e a vaga já se liberou. "
            "Nada foi gravado agora.",
            409,
        )
    if hasattr(renuncia, "sem_efeito"):
        raise DomainError(
            nomes.RENUNCIA_SEM_EFEITO,
            f"A renúncia {renuncia.protocolo} foi tornada sem efeito em "
            f"{timezone.localtime(renuncia.sem_efeito.decidida_em):%d/%m/%Y}. "
            "Nada foi gravado agora.",
            409,
        )
    return renuncia


__all__ = [
    "convocacao_do_registro",
    "fundamento_do_registro",
    "registrar_renuncia",
    "tornar_sem_efeito",
]
