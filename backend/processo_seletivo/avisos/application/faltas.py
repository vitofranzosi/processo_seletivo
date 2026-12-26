"""O que falta a uma pessoa convocada, lido da situação da resposta (213, FR-11701).

**A leitura é a da `211`**, que o lote do não atendimento, o aceite e a tela já fazem. Aqui só se
escolhe o que cabe num e-mail; uma segunda regra de "precisa agir" mandaria lembrete a quem a página
diz que já terminou.
"""

from dataclasses import replace

from processo_seletivo.avisos.domain.lembrete import Faltas
from processo_seletivo.avisos.domain.pendencia import Pendente


def de_modalidade(item):
    """O item exigido por modalidade — `modalityId` ou `modalityCode` no requisito (134)."""
    return item.modalidade_id is not None or bool(item.modalidade_codigo)


def como_o_texto_o_diz(lido):
    return Pendente(lido.nome, de_modalidade(lido.item))


def _com_a_condicao(lido):
    return Pendente(f"{lido.nome}, {lido.condicao}", de_modalidade(lido.item))


def faltas_da(resposta):
    """`Faltas` da `Resposta` de uma convocação; vazio quando a vez não é da pessoa.

    O que se entrega fora do portal só entra depois de alguém dizer que faltou (217): do balcão o
    sistema não sabe nada, e "falta enviar" seria falso.
    """
    from processo_seletivo.convocacao.domain import nomes

    documentos = resposta.documentos
    presencial = bool(resposta.atendimento and resposta.atendimento.presencial)
    orientacao = resposta.atendimento.orientacao if resposta.atendimento else None
    condicionais = [
        lido
        for lido in (documentos.pedidos if documentos.recebe_arquivo else [])
        if lido.obrigatorio and lido.condicional and lido.estado == nomes.ITEM_A_APRESENTAR
    ]
    # A pendência sobre o que nem chegou é envio, e não correção, como no portal (118).
    nunca_chegaram = [
        lido for lido in resposta.desconformes if documentos.recebe_arquivo and not lido.vigente
    ]
    a_enviar = [*resposta.por_apresentar, *nunca_chegaram]
    a_corrigir = [lido for lido in resposta.desconformes if lido not in nunca_chegaram]
    return Faltas(
        a_enviar=tuple(como_o_texto_o_diz(lido) for lido in a_enviar),
        a_corrigir=tuple(como_o_texto_o_diz(lido) for lido in a_corrigir),
        se_for_o_caso=tuple(_com_a_condicao(lido) for lido in condicionais),
        requerimento=resposta.requerimento.falta_na_chamada,
        a_levar=presencial,
        local=(orientacao.local or "") if presencial and orientacao else "",
    )


def nao_enviados(resposta):
    """Só o que ainda não chegou, para o aviso de pendência, que já lista o que se corrige."""
    return replace(
        faltas_da(resposta),
        a_enviar=tuple(como_o_texto_o_diz(lido) for lido in resposta.por_apresentar),
        a_corrigir=(),
    )


__all__ = ["como_o_texto_o_diz", "de_modalidade", "faltas_da", "nao_enviados"]
