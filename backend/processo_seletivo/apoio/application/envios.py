"""Enviar e registrar: a porta de toda mensagem fora da fila dos avisos (235, FR-13730; 239).

**Não é um remetente a mais.** Quem compõe a mensagem e responde pela situação dela na `FR-084` da
`010` continua sendo cada módulo; aqui a mensagem chega pronta, ganha identificador, é registrada,
sai, e o registro ganha o que o servidor respondeu.

**O que o envio levantar, esta função levanta**: cada remetente já sabe o que fazer com a falha, e
o registro não muda isso.
"""

import logging

from django.db import transaction
from django.utils import timezone

from processo_seletivo.avisos.domain import nomes as dos_avisos
from processo_seletivo.avisos.domain import resposta
from processo_seletivo.shared import correio, requisicao

logger = logging.getLogger("processo_seletivo.apoio")


def preparar(*, tipo, para, inscricao_id=None, pessoa="", pedido_id=None):
    """O registro, antes de haver envio: `enviar` o recebe pronto (239, FR-14112).

    **Para quem envia dentro de uma transação.** Nascido dentro dela, ele sumiria com ela se o
    processo caísse no meio, e é justamente essa queda que ele existe para contar.
    """
    return _nascer(
        tipo=tipo,
        endereco=para.strip().lower(),
        inscricao_id=inscricao_id,
        pessoa=pessoa,
        pedido_id=pedido_id,
        identificador=correio.novo_identificador(),
    )


def desistir(registro):
    """Não houve envio: o registro que `preparar` criou não conta nada, e sai."""
    if registro is None:
        return
    try:
        with transaction.atomic():
            registro.delete()
    except Exception as erro:  # noqa: BLE001 — sobra um "não se sabe", e nada mais
        _falhou(erro)


def nao_se_compos(registro, erro):
    """A mensagem não chegou a existir: diz isso, se o registro ainda não diz outra coisa."""
    if registro is None or registro.detalhe_tecnico:
        return
    # Aceita não traz detalhe: a transação que falhou **depois** de a mensagem sair não a desdiz.
    if registro.resultado == dos_avisos.INDETERMINADA:
        _concluir(
            registro,
            dos_avisos.FALHA_DEFINITIVA,
            f"{type(erro).__name__}: a mensagem não se compôs",
        )


def enviar(mensagem, *, tipo, inscricao_id=None, pessoa="", pedido_id=None, registro=None):
    """Envia `mensagem` e devolve quantas o servidor aceitou."""
    registro = registro or preparar(
        tipo=tipo,
        para=mensagem.to[0],
        inscricao_id=inscricao_id,
        pessoa=pessoa,
        pedido_id=pedido_id,
    )
    mensagem.extra_headers.setdefault(
        "Message-ID", registro.identificador if registro else correio.novo_identificador()
    )
    conexao = mensagem.get_connection()
    try:
        # A conexão se abre antes, à parte: se é ela que falha, nada saiu, e o registro pode
        # dizê-lo. Dentro do envio, o mesmo erro deixaria a dúvida.
        conexao.open()
    except Exception as erro:
        _concluir(
            registro,
            dos_avisos.FALHA_TEMPORARIA,
            f"{type(erro).__name__}: a conexão com o servidor de correio não se abriu",
        )
        raise
    try:
        enviadas = mensagem.send(fail_silently=False)
    except Exception as erro:
        classificacao = resposta.do_envio(erro=erro)
        _concluir(registro, classificacao.resultado, classificacao.detalhe)
        raise
    finally:
        _fechar(conexao)
    classificacao = resposta.do_envio(enviadas=enviadas)
    _concluir(registro, classificacao.resultado, classificacao.detalhe)
    return enviadas


def _fechar(conexao):
    try:
        conexao.close()
    except Exception:  # noqa: BLE001 — fechar mal não desfaz o que saiu
        logger.warning("A conexão de correio não se fechou com limpeza.")


def _nascer(**campos):
    from processo_seletivo.apoio.models import EnvioDeMensagem

    try:
        with transaction.atomic():
            return EnvioDeMensagem.objects.create(
                iniciado_em=timezone.now(), correlacao=requisicao.correlacao(), **campos
            )
    except Exception as erro:  # noqa: BLE001 — a mensagem sai com ou sem registro
        _falhou(erro)
        return None


def _concluir(registro, resultado, detalhe):
    if registro is None:
        return
    try:
        with transaction.atomic():
            registro.resultado, registro.detalhe_tecnico = resultado, detalhe[:200]
            registro.save(update_fields=["resultado", "detalhe_tecnico"])
    except Exception as erro:  # noqa: BLE001 — a mensagem já saiu, ou já não saiu
        _falhou(erro)


def _falhou(erro):
    logger.error(
        "O envio não foi registrado (%s).",
        type(erro).__name__,
        extra={"code": "registro_do_envio_falhou"},
    )


__all__ = ["desistir", "enviar", "nao_se_compos", "preparar"]
