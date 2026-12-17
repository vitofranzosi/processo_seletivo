"""Detecção transacional do caso depois que a inscrição recebeu protocolo (182)."""

import hashlib
from uuid import UUID

from django.db import connection
from django.db.models import F

from processo_seletivo.coincidencias.application.evidencias import documentos_reaproveitaveis
from processo_seletivo.coincidencias.models import (
    CasoDeCpfCoincidente,
    SolicitacaoDeEvidencia,
)
from processo_seletivo.inscricoes.domain.periodo import evento_designado
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.domain.elevacao import elevar

ATOR_DA_DETECCAO = "sistema:coincidencia-cpf"


def _travar_edital_e_cpf(edital_id, cpf_normalizado):
    """Serializa a ausência do caso; a unicidade continua como última barreira."""
    if connection.vendor != "postgresql":
        return
    material = f"coincidencia:{edital_id}:{cpf_normalizado}".encode()
    chave = int.from_bytes(hashlib.sha256(material).digest()[:8], "big", signed=True)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [chave])


def atualizar_apos_submissao(*, inscricao, versao, agora, avisar_candidatos=True):
    """Abre/atualiza o caso sem transformar CPF em reserva ou causa de recusa.

    Deve ser chamado na mesma transação do envio e somente depois da mudança para SUBMETIDA.
    O universo continua derivado das inscrições: nenhuma tabela paralela pode esquecer uma linha.

    **Todo Edital, sem regra declarada** (193, FR-9500, FR-9510). A `182` só detectava no Edital
    cuja versão publicada trazia a regra; o Edital sem ela ficava fora do fluxo, sem caso e sem
    trava — o contrário do que a proteção pede.

    `avisar_candidatos=False` é do comando que abre os casos das coincidências antigas
    (`abrir_casos_de_cpf_coincidente`): com o período de inscrições encerrado, o aviso pediria um
    documento que já não se pode enviar (FR-9511).
    """
    _travar_edital_e_cpf(inscricao.edital_id, inscricao.cpf_normalizado)
    universo = list(
        Inscricao.objects.filter(
            edital_id=inscricao.edital_id,
            cpf_normalizado=inscricao.cpf_normalizado,
            status=Inscricao.Status.SUBMETIDA,
        ).order_by("submitted_at", "protocolo", "id")
    )
    sujeitos = {item.identity_subject for item in universo}
    if len(sujeitos) < 2:
        return None

    caso, criado = CasoDeCpfCoincidente.objects.get_or_create(
        edital_id=inscricao.edital_id,
        cpf_normalizado=inscricao.cpf_normalizado,
        defaults={"detectado_em": agora, "alterado_em": agora},
    )
    if not criado:
        CasoDeCpfCoincidente.objects.filter(pk=caso.pk).update(
            revisao=F("revisao") + 1,
            alterado_em=agora,
        )
        caso.refresh_from_db()

    # O Evento das inscrições, que é o prazo do envio desde a `193` (FR-9520). O prazo é lido da
    # versão vigente (`evidencias.periodo_do_envio`), e não daqui; a coluna guarda a referência
    # porque é obrigatória. Sem Evento designado o Edital não recebe inscrição pelo sistema, e
    # nenhum envio chega a este ponto — o zero é só para a coluna não recusar o envio.
    designado = evento_designado(elevar(versao.content))
    evento_id = UUID(str(designado["id"])) if designado and designado.get("id") else UUID(int=0)
    for sujeito in sorted(sujeitos):
        if documentos_reaproveitaveis(
            edital_id=inscricao.edital_id,
            cpf_normalizado=inscricao.cpf_normalizado,
            identity_subject=sujeito,
            versoes_conhecidas={versao.pk: versao},
        ):
            continue
        SolicitacaoDeEvidencia.objects.get_or_create(
            caso=caso,
            identity_subject=sujeito,
            antecessora=None,
            defaults={
                "evento_id_publicado": evento_id,
                "versao_consolidada": versao,
                "motivo": SolicitacaoDeEvidencia.Motivo.INICIAL,
                "solicitada_por": ATOR_DA_DETECCAO,
                "solicitada_em": agora,
            },
        )
    if avisar_candidatos:
        from processo_seletivo.coincidencias.application.avisos import SOLICITACAO, preparar

        preparar(
            caso=caso,
            evento=SOLICITACAO,
            solicitado_por=ATOR_DA_DETECCAO,
            solicitado_em=agora,
        )
    if criado:
        from processo_seletivo.coincidencias.application.notificacoes import programar_abertura

        programar_abertura(caso=caso)
    return caso


def atualizar_apos_cancelamento(*, inscricao, agora):
    """O caso que a inscrição cancelada integrava muda de universo (190, FR-9226).

    **Nada se apaga e nenhum estado se grava.** O universo é derivado das inscrições enviadas, e a
    cancelada sai dele sozinha; o caso que fica com uma só identidade é lido como dissolvido pela
    aferição (`participacao.py`), sem flag (D-012 da `190`; FR-8422). O que este passo faz é o que
    a nova inscrição já fazia: avançar a revisão do caso, para que a prévia ainda não confirmada de
    um ato consumidor deixe de valer (FR-8415).

    Na mesma transação do cancelamento, e com a mesma trava da abertura: uma submissão concorrente
    com o mesmo CPF espera, e lê o universo já sem a cancelada.
    """
    if not inscricao.cpf_normalizado:
        return None
    _travar_edital_e_cpf(inscricao.edital_id, inscricao.cpf_normalizado)
    atualizados = CasoDeCpfCoincidente.objects.filter(
        edital_id=inscricao.edital_id, cpf_normalizado=inscricao.cpf_normalizado
    ).update(revisao=F("revisao") + 1, alterado_em=agora)
    return atualizados or None
