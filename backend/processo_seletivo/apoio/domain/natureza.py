"""De quem é a vez em cada inscrição (247, FR-14910 a FR-14915, D-002).

**Nenhuma regra do certame mora aqui.** A situação chega pronta do portal, e a tabela só responde
"quem age agora". Situação sem linha sai sem etiqueta, e nunca com uma errada; a suíte a acusa.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Natureza:
    chave: str
    rotulo: str
    #: A ordem da lista: quem precisa agir vem primeiro.
    ordem: int


ACAO = Natureza("acao", "Ação necessária", 0)
ANALISE = Natureza("analise", "Em análise", 1)
AGUARDA = Natureza("aguarda", "Aguardando próxima etapa", 2)
SEM_PENDENCIA = Natureza("nada", "Sem pendências", 3)
ENCERRADA = Natureza("fim", "Encerrada", 4)

#: Pelo código da situação do portal. A convocação em aberto depende de quem age, e a que esperava
#: num Edital que terminou não espera mais: as duas saem de `da_situacao`.
DA_SITUACAO = {
    "CONVOCADO": ANALISE,
    "ELIMINADO": ENCERRADA,
    "AGUARDANDO_CHAMADA": AGUARDA,
    "AGUARDANDO_DEFINITIVO": AGUARDA,
    "NAO_CLASSIFICADO": SEM_PENDENCIA,
    "INSCRICAO_ENVIADA": AGUARDA,
    "INSCRICAO_RECEBIDA": AGUARDA,
    "INSCRICAO_ACEITA_PRELIMINAR": AGUARDA,
    "INSCRICAO_NAO_ACEITA_PRELIMINAR": AGUARDA,
    "INSCRICAO_ACEITA": AGUARDA,
    "INSCRICAO_NAO_ACEITA": SEM_PENDENCIA,
    "PASSO_PENDENTE": ACAO,
    "PASSO_AGUARDA_COMISSAO": ANALISE,
    "PASSO_AGUARDA_RESULTADO": ANALISE,
    "EDITAL_CANCELADO": ENCERRADA,
    "INSCRICAO_SEM_EFEITO": ENCERRADA,
    "RENUNCIA_CONFIRMADA": ENCERRADA,
    "RENUNCIA_REGISTRADA": ENCERRADA,
    "DESFECHO_ACEITE": SEM_PENDENCIA,
    "DESFECHO_REGULARIZACAO": SEM_PENDENCIA,
    "DESFECHO_INDEFERIMENTO": ENCERRADA,
    "DESFECHO_DESISTENCIA_EXPRESSA": ENCERRADA,
    "DESFECHO_NAO_ATENDIMENTO": ENCERRADA,
    "DESFECHO_INERCIA": ENCERRADA,
    "DESFECHO_RECLASSIFICACAO": ENCERRADA,
}

#: Prazo próximo: faltam três dias ou menos (FR-14911).
DIAS_DO_PRAZO_PROXIMO = 3


def da_situacao(
    situacao, *, terminou=False, processo_final=False, recurso_em_analise=False, identificar=False
):
    """A natureza de uma inscrição enviada, ou `None` para a situação que a tabela não conhece.

    `terminou` é o fim do Edital ou do Processo, e `processo_final`, só o do Processo, que é o que
    encerra a convocação sem resultado: ninguém mais a registra. `identificar` é o documento de
    identificação que a comissão pediu e ainda não chegou.
    """
    natureza = DA_SITUACAO.get(situacao.codigo)
    if natureza is None:
        return None
    if situacao.codigo == "CONVOCADO":
        return ENCERRADA if processo_final else ACAO if situacao.vez_da_pessoa else ANALISE
    if identificar and natureza is not ENCERRADA:
        return ACAO
    if recurso_em_analise and natureza in (AGUARDA, SEM_PENDENCIA, ENCERRADA):
        return ANALISE
    # Quem ainda pode ser chamado na validade continua esperando, e o portal o diz provisório.
    if terminou and natureza is AGUARDA and not situacao.provisoria:
        return ENCERRADA
    return natureza


__all__ = [
    "ACAO",
    "AGUARDA",
    "ANALISE",
    "DA_SITUACAO",
    "DIAS_DO_PRAZO_PROXIMO",
    "ENCERRADA",
    "SEM_PENDENCIA",
    "Natureza",
    "da_situacao",
]
