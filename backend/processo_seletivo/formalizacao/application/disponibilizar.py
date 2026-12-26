"""Definir os documentos e designar quem os recebe, num gesto só (218, FR-12245, D-008).

**Os dois comandos de sempre, numa transação.** Nenhuma regra mora aqui: a base de cada ato, o
motivo, o papel, a autodesignação e a designação já vigente são conferidos por `definir` e por
`designar`, e cada um grava a própria linha e o próprio evento. O que este gesto acrescenta é que os
dois valem ou nenhum vale: uma definição gravada com a designação recusada deixaria a presidência
achando que o setor já recebe.
"""

from django.db import transaction

from processo_seletivo.formalizacao.application import definir, designar
from processo_seletivo.formalizacao.domain import nomes
from processo_seletivo.shared.api.problems import DomainError


def disponibilizar(actor, *, edital_id, requisitos, pessoa, perfis, motivo, now, correlation_id=""):
    """`(definição, designação)`, com o mesmo motivo nas duas."""
    if not any(str(requisito).strip() for requisito in requisitos):
        # Sem documento, a definição é a decisão de que nada vai ao setor: designar alguém para
        # receber nada seria contradizê-la no mesmo ato.
        raise DomainError(
            nomes.SEM_DOCUMENTO,
            "Marque ao menos um documento para o setor receber, ou deixe para designar depois.",
            422,
        )
    with transaction.atomic():
        definicao = definir.definir(
            actor=actor,
            edital_id=edital_id,
            requisitos=requisitos,
            motivo=motivo,
            correlation_id=correlation_id,
        )
        designacao = designar.designar(
            actor,
            edital_id=edital_id,
            pessoa=pessoa,
            perfis=perfis,
            motivo=motivo,
            now=now,
            correlation_id=correlation_id,
        )
    return definicao, designacao


__all__ = ["disponibilizar"]
