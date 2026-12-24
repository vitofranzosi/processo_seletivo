"""Quem alcança o diagnóstico do ambiente: a permissão, o escopo e a pessoa (223, FR-12500 a 12505).

**A recusa é daqui, e a tela é a segunda barreira** (FR-12502). Todo caso de uso da página chama
`exigir_permissao` antes de ler ou gravar; um teste de autorização os chama sem tela e prova a
recusa de cada papel que não é o Administrador institucional.

**Os gestos pedem uma pessoa, e não só um ator** (FR-12503). Pedir a verificação, enviar a mensagem
de teste, informar o recebimento e gerar o relatório ficam registrados com o nome de alguém, e a
mensagem de teste vai ao e-mail dessa pessoa. O ator da demonstração não é ninguém no registro de
pessoas: é recusado aqui, com a explicação, e não só na view.
"""

from django.contrib.auth import get_user_model

from processo_seletivo.seguranca.acessos import ESCOPO_INSTITUCIONAL
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR
from processo_seletivo.shared.api.problems import DomainError

PERMISSAO = "ambiente:diagnosticar"
BASE = base_de_permissao("diagnosticar o ambiente")

SO_ENTRADA_INSTITUCIONAL = "diagnostico_so_entrada_institucional"
FRASE_DA_DEMONSTRACAO = (
    "O diagnóstico do ambiente é da entrada institucional; a demonstração não o alcança."
)


def exigir_permissao(ator):
    """FR-12502: a permissão **e** o escopo institucional, conferidos no caso de uso."""
    require_authorization_base(
        ator is not None and ator.can(PERMISSAO) and ator.institution_scope == ESCOPO_INSTITUCIONAL,
        bases=[BASE],
    )


def recusar_a_demonstracao():
    return DomainError(SO_ENTRADA_INSTITUCIONAL, FRASE_DA_DEMONSTRACAO, 403)


def pessoa_de(ator):
    """A pessoa da entrada institucional por trás do ator, ou `None`. Não confere permissão."""
    if ator is None or not str(ator.subject).startswith(PREFIXO_DO_IDENTIFICADOR):
        return None
    return get_user_model().objects.filter(username=ator.subject, is_active=True).first()


def exigir_pessoa(ator):
    """A permissão, o escopo e a pessoa — o que todo gesto da página exige (FR-12503)."""
    exigir_permissao(ator)
    pessoa = pessoa_de(ator)
    if pessoa is None:
        raise recusar_a_demonstracao()
    return pessoa
