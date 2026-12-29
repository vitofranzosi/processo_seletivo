"""A quem perguntar sobre um Edital: o contato que ele declara, senão o canal da unidade (238).

**Uma resolução, usada por toda mensagem e toda tela de Edital** (FR-14041). Antes, cada uma
perguntava o canal à unidade, e o Edital com canal próprio era o único a não ter como dizê-lo.

**O contato é o da versão em vigor agora** (D-003): quem retifica o endereço quer as respostas no
novo, inclusive as da mensagem que já esperava na fila. Texto confirmado não muda;
o `Reply-To`, sim.
"""

from dataclasses import replace

from processo_seletivo.editais.domain import contato as regra_do_contato
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.unidades.application import identificacao


def contato_vigente(edital_id):
    """O `Contato` da versão em vigor; vazio sem versão em vigor ou sem contato declarado."""
    try:
        versao = effective_version(edital_id=edital_id)
    except DomainError:
        return regra_do_contato.Contato()
    return regra_do_contato.do_conteudo(versao.content)


def do_edital(edital, *, conteudo=None):
    """A `Identificacao` da unidade do Edital, com o canal dele no lugar do da unidade.

    `conteudo` é o da versão vigente, para quem já o leu.
    """
    unidade = identificacao.da_unidade(edital.institution_scope)
    contato = (
        contato_vigente(edital.id) if conteudo is None else regra_do_contato.do_conteudo(conteudo)
    )
    return replace(unidade, atendimento=contato.email) if contato.declarado else unidade


__all__ = ["contato_vigente", "do_edital"]
