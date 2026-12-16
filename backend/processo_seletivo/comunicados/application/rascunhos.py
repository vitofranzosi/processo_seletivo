"""O rascunho: criar, gravar, descartar, preparar o substituto e desligar do alvo (atos.md).

**O rascunho é do Edital, e não de quem o criou** (FR-9412), e não há trava de edição: a gravação
concorrente é recusada pela revisão (FR-9453, T-012), e o texto de quem perdeu volta à tela. Gravar
não vai à trilha — cada "guardar" encheria o Histórico —; criar e descartar vão, sem o texto
(FR-9464, FR-9475).
"""

import json

from django.db.models import F

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.comunicados.application.comando import (
    comando_de_comunicado,
    nao_encontrado,
)
from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.comunicados.domain import texto as dominio_do_texto
from processo_seletivo.comunicados.models import Comunicado, RascunhoDeComunicado
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.unidades.application.selectors import identificador


def _exigir_chave(chave):
    if not str(chave or "").strip():
        raise DomainError(
            "idempotency_key_obrigatoria", "Recarregue a página e tente de novo.", 422
        )


def _rascunho(edital, rascunho_id):
    """O rascunho deste Edital, ou 404 — o de outro Edital é indistinguível do inexistente."""
    chave = identificador(rascunho_id)
    rascunho = (
        RascunhoDeComunicado.objects.filter(pk=chave, edital=edital).first() if chave else None
    )
    if rascunho is None:
        raise nao_encontrado()
    return rascunho


def _exigir_aberto(rascunho):
    if not rascunho.aberto:
        raise DomainError(
            nomes.RASCUNHO_ENCERRADO,
            "Este rascunho já foi publicado ou descartado, e não se altera mais.",
            409,
        )


def _recusa_da_revisao(rascunho_id):
    """`rascunho_alterado` com quem gravou antes e quando (FR-9453)."""
    from django.utils import timezone

    atual = RascunhoDeComunicado.objects.get(pk=rascunho_id)
    if not atual.aberto:
        _exigir_aberto(atual)
    quando = timezone.localtime(atual.alterado_em)
    return DomainError(
        nomes.RASCUNHO_ALTERADO,
        f"Este rascunho foi alterado por {atual.alterado_por} às {quando:%H:%M}, depois que você o "
        "abriu. O seu texto está abaixo; copie o que quiser manter e recarregue o rascunho.",
        409,
    )


def _edital_por_extenso(edital):
    return f"Edital {edital.number}/{edital.year}"


def criar_rascunho(*, actor, edital_id, idempotency_key, correlation_id=""):
    """Um rascunho vazio, `revisao = 1`, com o evento de criação (FR-9417)."""
    _exigir_chave(idempotency_key)
    with comando_de_comunicado(
        actor=actor,
        edital_id=edital_id,
        capacidade=nomes.ELABORAR,
        operation=nomes.IDEMPOTENCIA_CRIAR,
        payload={"edital": str(edital_id)},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        rascunho = RascunhoDeComunicado.objects.create(
            edital=ctx.edital,
            criado_por=actor.subject,
            criado_em=ctx.now,
            alterado_por=actor.subject,
            alterado_em=ctx.now,
        )
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=nomes.RASCUNHO_CRIAR,
            aggregate=rascunho,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=f"Rascunho de comunicado criado no {_edital_por_extenso(ctx.edital)}.",
            idempotency_key=idempotency_key,
            detalhe={"edital": str(ctx.edital.id)},
        )
        declarado = {"id": str(rascunho.id)}
        ctx.concluir(201, declarado)
        return declarado


def gravar_rascunho(
    *,
    actor,
    edital_id,
    rascunho_id,
    revisao_lida,
    titulo,
    texto,
    autoridade_id=None,
    motivo_do_sem_efeito=None,
):
    """Grava título, texto, autoridade e o motivo do substituto, se a revisão lida é a atual.

    **Não recusa por CPF nem por caractere** (FR-9454, FR-9462): devolve os avisos, e a recusa é da
    publicação. O motivo do substituto grava como veio, vazio inclusive: o aviso aparece, e a
    publicação o recusa — mantê-lo em silêncio mandaria ao documento um motivo que a pessoa apagou.
    """
    with comando_de_comunicado(actor=actor, edital_id=edital_id, capacidade=nomes.ELABORAR) as ctx:
        rascunho = _rascunho(ctx.edital, rascunho_id)
        _exigir_aberto(rascunho)
        try:
            revisao = int(revisao_lida)
        except (TypeError, ValueError):
            revisao = 0
        campos = {
            "titulo": str(titulo or ""),
            "texto": str(texto or ""),
            "autoridade_id": identificador(autoridade_id),
            "revisao": F("revisao") + 1,
            "alterado_por": actor.subject,
            "alterado_em": ctx.now,
        }
        if rascunho.alvo_id and motivo_do_sem_efeito is not None:
            campos["motivo_do_sem_efeito"] = str(motivo_do_sem_efeito).strip()
        gravadas = RascunhoDeComunicado.objects.filter(
            pk=rascunho.pk,
            revisao=revisao,
            situacao=RascunhoDeComunicado.Situacao.RASCUNHO,
            publicado_como__isnull=True,
        ).update(**campos)
        if not gravadas:
            raise _recusa_da_revisao(rascunho.pk)
        rascunho.refresh_from_db()
        return {
            "revisao": rascunho.revisao,
            "problemas": dominio_do_texto.problemas(
                rascunho.titulo,
                rascunho.texto,
                rascunho.motivo_do_sem_efeito if rascunho.alvo_id else None,
            ),
        }


def descartar_rascunho(*, actor, edital_id, rascunho_id, idempotency_key, correlation_id=""):
    """Retira o rascunho das listas e preserva o registro, com a trilha (FR-9420).

    **Disponível também com o Edital cancelado** (FR-9457): é a única escrita que a recusa de
    estado não alcança. Não se desfaz, e não consome número.
    """
    _exigir_chave(idempotency_key)
    with comando_de_comunicado(
        actor=actor,
        edital_id=edital_id,
        capacidade=nomes.ELABORAR,
        operation=nomes.IDEMPOTENCIA_DESCARTAR,
        payload={"rascunho": str(rascunho_id)},
        idempotency_key=idempotency_key,
        so_descarte=True,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        rascunho = _rascunho(ctx.edital, rascunho_id)
        _exigir_aberto(rascunho)
        rascunho.situacao = RascunhoDeComunicado.Situacao.DESCARTADO
        rascunho.descartado_por = actor.subject
        rascunho.descartado_em = ctx.now
        rascunho.save(update_fields=["situacao", "descartado_por", "descartado_em"])
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=nomes.RASCUNHO_DESCARTAR,
            aggregate=rascunho,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=f"Rascunho de comunicado descartado no {_edital_por_extenso(ctx.edital)}.",
            idempotency_key=idempotency_key,
            detalhe={"edital": str(ctx.edital.id)},
        )
        declarado = {"id": str(rascunho.id)}
        ctx.concluir(200, declarado)
        return declarado


def texto_dos_blocos(blocos):
    """O texto de volta, dos blocos gravados: parágrafos por linha em branco, itens com "•"."""
    partes, anterior_item = [], False
    for bloco in blocos:
        if "item" in bloco:
            partes.append(("\n" if anterior_item else "\n\n") + f"• {bloco['item']}")
            anterior_item = True
        else:
            partes.append(f"\n\n{bloco['paragrafo']}")
            anterior_item = False
    return "".join(partes).strip()


def alvo_do_edital(edital, numero):
    """O comunicado nº N deste Edital, ou 404."""
    try:
        numero = int(numero)
    except (TypeError, ValueError):
        raise nao_encontrado() from None
    alvo = Comunicado.objects.filter(edital=edital, numero=numero).defer("documento").first()
    if alvo is None:
        raise nao_encontrado()
    return alvo


def exigir_alvo_valido(alvo):
    """O alvo não foi tornado sem efeito, e não é só de sem efeito (FR-9445, FR-9446, FR-9458)."""
    quem = Comunicado.objects.filter(torna_sem_efeito=alvo).values_list("numero", flat=True).first()
    if quem is not None:
        raise DomainError(
            nomes.JA_SEM_EFEITO,
            f"O Comunicado nº {alvo.numero} já foi tornado sem efeito pelo Comunicado nº {quem}.",
            409,
        )
    if alvo.so_sem_efeito:
        raise DomainError(
            nomes.ALVO_SO_SEM_EFEITO,
            f"O Comunicado nº {alvo.numero} só tornou outro sem efeito, e não pode ser tornado sem "
            "efeito.",
            409,
        )


def exigir_motivo(motivo):
    motivo = str(motivo or "").strip()
    if not (dominio_do_texto.MINIMO_DO_MOTIVO <= len(motivo) <= dominio_do_texto.LIMITE_DO_MOTIVO):
        raise DomainError(
            nomes.MOTIVO_INVALIDO,
            f"Escreva o motivo, de {dominio_do_texto.MINIMO_DO_MOTIVO} a "
            f"{dominio_do_texto.LIMITE_DO_MOTIVO} caracteres.",
            422,
            campo="motivo",
        )
    return motivo


def preparar_substituto(*, actor, edital_id, numero, motivo, idempotency_key, correlation_id=""):
    """Um rascunho com o título e o texto do alvo, ligado a ele e com o motivo (FR-9441).

    O alvo **não** fica sem efeito aqui: só quando o substituto for publicado, na mesma transação
    da publicação.
    """
    _exigir_chave(idempotency_key)
    with comando_de_comunicado(
        actor=actor,
        edital_id=edital_id,
        capacidade=nomes.ELABORAR,
        operation=nomes.IDEMPOTENCIA_SUBSTITUTO,
        payload={"numero": str(numero), "motivo": str(motivo or "").strip()},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        alvo = alvo_do_edital(ctx.edital, numero)
        exigir_alvo_valido(alvo)
        motivo = exigir_motivo(motivo)
        conteudo = json.loads(bytes(alvo.conteudo_publico))
        rascunho = RascunhoDeComunicado.objects.create(
            edital=ctx.edital,
            titulo=alvo.titulo,
            texto=texto_dos_blocos(conteudo.get("blocos") or []),
            # A autoridade do alvo vem preenchida: é a escolha mais provável, e continua mudável.
            autoridade_id=alvo.signatario_id,
            alvo=alvo,
            motivo_do_sem_efeito=motivo,
            criado_por=actor.subject,
            criado_em=ctx.now,
            alterado_por=actor.subject,
            alterado_em=ctx.now,
        )
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=nomes.RASCUNHO_CRIAR,
            aggregate=rascunho,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=(
                f"Rascunho de comunicado criado no {_edital_por_extenso(ctx.edital)}, para tornar "
                f"sem efeito o Comunicado nº {alvo.numero}."
            ),
            idempotency_key=idempotency_key,
            detalhe={"edital": str(ctx.edital.id), "alvo": alvo.numero},
        )
        declarado = {"id": str(rascunho.id)}
        ctx.concluir(201, declarado)
        return declarado


def desligar_do_alvo(*, actor, edital_id, rascunho_id, revisao_lida):
    """O substituto vira comunicado comum, com o texto que tinha (FR-9458). Sem trilha."""
    with comando_de_comunicado(actor=actor, edital_id=edital_id, capacidade=nomes.ELABORAR) as ctx:
        rascunho = _rascunho(ctx.edital, rascunho_id)
        _exigir_aberto(rascunho)
        if rascunho.alvo_id is None:
            raise DomainError(
                nomes.RASCUNHO_SEM_ALVO,
                "Este rascunho não torna nenhum comunicado sem efeito.",
                409,
            )
        try:
            revisao = int(revisao_lida)
        except (TypeError, ValueError):
            revisao = 0
        gravadas = RascunhoDeComunicado.objects.filter(
            pk=rascunho.pk, revisao=revisao, publicado_como__isnull=True
        ).update(
            alvo=None,
            motivo_do_sem_efeito="",
            revisao=F("revisao") + 1,
            alterado_por=actor.subject,
            alterado_em=ctx.now,
        )
        if not gravadas:
            raise _recusa_da_revisao(rascunho.pk)
        return {"revisao": revisao + 1}
