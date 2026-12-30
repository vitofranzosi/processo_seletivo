"""Quem administra o serviço de IA (252, FR-15619)."""

from processo_seletivo.ia.domain import nomes
from processo_seletivo.seguranca.acessos import ESCOPO_INSTITUCIONAL
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR
from processo_seletivo.shared.api.problems import DomainError

BASE = base_de_permissao("administrar o serviço de IA")


def exigir(ator):
    """A permissão, o escopo institucional e uma pessoa da entrada institucional por trás."""
    require_authorization_base(
        ator is not None
        and ator.can(nomes.ADMINISTRAR)
        and ator.institution_scope == ESCOPO_INSTITUCIONAL,
        bases=[BASE],
    )
    if not str(ator.subject).startswith(PREFIXO_DO_IDENTIFICADOR):
        raise DomainError(
            nomes.SO_ENTRADA_INSTITUCIONAL,
            "O serviço de IA é da entrada institucional; a demonstração não o alcança.",
            403,
        )


def motivo_de(texto):
    texto = (texto or "").strip()
    if not texto:
        raise DomainError(nomes.MOTIVO_OBRIGATORIO, "Informe o motivo.", 422, campo="motivo")
    return texto
