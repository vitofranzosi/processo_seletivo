"""Os passos da configuração, pelos casos de uso (252)."""

from processo_seletivo.ia.application import conferencia, configuracao
from processo_seletivo.ia.domain import nomes
from tests.fixtures.servico_de_ia import CHAVE

MODELO = "conversa-27b"


def conferir(ator, simulado, *, modelo=MODELO, chave=None):
    """A conferência até o fim. Volta com o estado em que parou."""
    chave = chave or configuracao.conectar(ator, endereco=simulado.endereco, chave=CHAVE)
    atual = conferencia.iniciar(ator, chave=chave, modelo=modelo)
    for _ in range(10):
        atual = conferencia.avancar(ator, atual.id)
        if atual.estado != nomes.EM_CURSO:
            return atual
    raise AssertionError("a conferência não terminou")


def configurar(ator, simulado, **opcoes):
    conferida = conferir(ator, simulado, **opcoes)
    assert conferida.estado == nomes.APROVADA, conferida.itens
    return configuracao.usar(ator, conferencia_id=conferida.id, motivo="Teste da 252")
