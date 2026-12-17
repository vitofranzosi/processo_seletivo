"""O Gestor, e a suspensão e a retomada pelo caminho da tela: prévia e publicação (194).

Compartilhado pelos testes do banco, do ato, dos avisos, da concorrência e das telas: todos partem
do mesmo gesto — a prévia que dá a assinatura, e a publicação que a confere —, e montá-lo de vários
jeitos faria cada arquivo testar uma variação da fixture em vez do ato.
"""

from itertools import count

from processo_seletivo.inscricoes.application import suspensao_atos as atos
from processo_seletivo.inscricoes.domain.suspensao import SUSPENDER
from tests.conftest import ator_institucional
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE

AUTORIDADE = str(AUTORIDADE_DA_SUITE)
MOTIVO = "Reavaliação da viabilidade de um dos polos de oferta."
_CHAVES = count(1)


def gestor():
    """O Gestor do Edital, com a capacidade de suspender e retomar (`QE-1` da 194)."""
    return ator_institucional("gustavo.gestor", SUSPENDER, "edital:encerrar", "edital:cancelar")


def chave(prefixo="s"):
    return f"{prefixo}-{next(_CHAVES):08d}"


def suspender(edital, ator=None, *, motivo=MOTIVO, chave_do_pedido=None):
    ator = ator or gestor()
    previa = atos.previa_da_suspensao(
        actor=ator, edital_id=edital.id, motivo=motivo, autoridade_id=AUTORIDADE
    )
    return atos.suspender(
        actor=ator,
        edital_id=edital.id,
        motivo=motivo,
        autoridade_id=AUTORIDADE,
        assinatura=previa.assinatura,
        idempotency_key=chave_do_pedido or chave("s"),
    )


def retomar(edital, ator=None, *, motivo="Polo confirmado pela direção.", chave_do_pedido=None):
    ator = ator or gestor()
    previa = atos.previa_da_retomada(
        actor=ator, edital_id=edital.id, motivo=motivo, autoridade_id=AUTORIDADE
    )
    return atos.retomar(
        actor=ator,
        edital_id=edital.id,
        motivo=motivo,
        autoridade_id=AUTORIDADE,
        assinatura=previa.assinatura,
        idempotency_key=chave_do_pedido or chave("r"),
    )
