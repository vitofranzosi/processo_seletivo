"""O serviço vigente, a conversa com ele e a suspensão (252, FR-15601, FR-15633 a FR-15637).

**Lido do banco a cada uso**: quem configurou pela interface não espera reinício.

**Suspender é parar de perguntar, e só isso.** Nenhuma outra página do GPS lê o estado daqui para
decidir o que faz (FR-15636).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from django.utils import timezone

from processo_seletivo.ia.domain import destino, falhas
from processo_seletivo.ia.domain.conversa import Devolucao
from processo_seletivo.ia.domain.falhas import FalhaDoServico
from processo_seletivo.ia.infrastructure import cofre, litellm
from processo_seletivo.ia.infrastructure.contagem import Contador
from processo_seletivo.ia.models import ConfiguracaoDoServico, EstadoDoServico

logger = logging.getLogger("processo_seletivo.ia")

#: O código que a troca do assistente já gravava quando outro modelo respondia (`071`).
MODELO_DIFERENTE = "MODELO_DIFERENTE"


@dataclass(frozen=True)
class ServicoVigente:
    configuracao: ConfiguracaoDoServico
    suspenso: bool

    @property
    def contador(self) -> Contador:
        return Contador(
            tokenizer=self.configuracao.tokenizer,
            proporcao=self.configuracao.proporcao,
            por_chamada=self.configuracao.por_chamada,
        )


def ultima():
    return (
        ConfiguracaoDoServico.objects.select_related("estado", "chave").order_by("-ordem").first()
    )


def vigente() -> ServicoVigente | None:
    """A última configuração gravada pela interface, ou `None`."""
    configuracao = ultima()
    if configuracao is None:
        return None
    return ServicoVigente(configuracao, suspenso=configuracao.estado.suspenso_em is not None)


def abrir_chave(chave) -> str:
    """A chave em claro, só para montar o pedido. `FalhaDoServico` quando não se lê."""
    try:
        return cofre.decifrar(chave.cifrada, origem=destino.origem_de(chave.endereco))
    except (cofre.SemChaveDeCifra, cofre.ChaveIlegivel):
        raise FalhaDoServico(
            falhas.CHAVE_ILEGIVEL, "a chave gravada não se lê nesta instalação"
        ) from None


def chave_legivel(configuracao) -> bool:
    try:
        abrir_chave(configuracao.chave)
    except FalhaDoServico:
        return False
    return True


def _estranha(configuracao, devolucao: Devolucao) -> bool:
    """Se quem respondeu não é quem a conferência viu (FR-15633)."""
    if devolucao.substitutos:
        return True
    if devolucao.modelo and devolucao.modelo not in configuracao.respondeu_como:
        return True
    return bool(configuracao.instalacoes) and devolucao.instalacao not in configuracao.instalacoes


def conversar(servico: ServicoVigente, mensagens, esquema, parametros) -> Devolucao:
    """Uma chamada ao serviço vigente, ou `FalhaDoServico`. Nenhuma retentativa."""
    configuracao = servico.configuracao
    if servico.suspenso:
        raise FalhaDoServico(falhas.SUSPENSO, "o serviço está suspenso até nova conferência")
    try:
        devolucao = litellm.conversar(
            configuracao.endereco,
            abrir_chave(configuracao.chave),
            configuracao.modelo,
            mensagens,
            esquema,
            parametros,
            tempo_limite=configuracao.espera,
            raciocinio=configuracao.raciocinio,
        )
    except FalhaDoServico as falha:
        _anotar(configuracao, falha.codigo)
        raise
    if _estranha(configuracao, devolucao):
        suspender(configuracao, devolucao)
        raise FalhaDoServico(MODELO_DIFERENTE, "respondeu uma instalação que não foi conferida")
    if configuracao.estado.falha:
        _anotar(configuracao, "")
    return devolucao


def suspender(configuracao, devolucao: Devolucao):
    vista = "substituto" if devolucao.substitutos else devolucao.instalacao or "não informada"
    # Só a primeira conta: duas respostas estranhas ao mesmo tempo são o mesmo acontecimento.
    mudou = EstadoDoServico.objects.filter(
        configuracao=configuracao, suspenso_em__isnull=True
    ).update(suspenso_em=timezone.now(), instalacao_estranha=vista)
    if mudou:
        logger.warning(
            "servico_de_ia_suspenso configuracao=%s instalacao=%s", configuracao.id, vista
        )


def _anotar(configuracao, codigo):
    EstadoDoServico.objects.filter(configuracao=configuracao).update(
        falha=codigo, falha_em=timezone.now() if codigo else None
    )
