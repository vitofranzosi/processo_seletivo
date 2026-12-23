"""Onde a última convocação do Edital foi publicada: a resposta que a próxima reaproveita (215).

**Lida dos atos, e não guardada à parte** (D-001). O Edital publicado diz que a convocação é "por
publicação", e não onde. Até a `215`, quem convocava respondia em todo ato; a convocação anterior já
diz onde saiu, com qual item do Edital, por quem e sob qual versão.

**Só sob a versão que vigora** (FR-11912, FR-11915). Uma Retificação pode ter mudado o lugar, e o
sistema não sabe se mudou: a pergunta volta. É também o que dispensa ler a versão de cada convocação
para saber a forma dela, que não é coluna: a forma é a dos Perfis desta versão.

**Reaproveitar não é presumir** (D-003). Sem ato anterior, não há resposta, e nada vem marcado.
"""

from dataclasses import dataclass
from datetime import datetime

from processo_seletivo.convocacao.models import (
    Convocacao,
    ConvocacaoPublicada,
    PublicacaoDeConvocados,
)
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import FORMA_POR_PUBLICACAO

GPS = "GPS"
EXTERNO = "EXTERNO"


@dataclass(frozen=True)
class LugarDaPublicacao:
    """A resposta vigente: onde, com qual item do Edital, e quem informou."""

    lugar: str
    item: str
    informado_por: str
    informado_em: datetime
    #: A publicação do GPS em que o item foi informado primeiro; `None` em outro lugar.
    numero: int | None = None

    @property
    def no_gps(self):
        return self.lugar == GPS


def _perfis_por_publicacao(versao):
    return [
        perfil.get("id")
        for perfil in (versao.content or {}).get("profiles") or []
        if perfil.get("callForm") == FORMA_POR_PUBLICACAO
    ]


def _por_publicacao(edital, versao):
    # A chamada feita fora do sistema e registrada depois (184) não respondeu à pergunta.
    return Convocacao.objects.filter(
        edital=edital,
        perfil_id__in=_perfis_por_publicacao(versao),
        registro_externo__isnull=True,
    )


def lugar_vigente(*, edital, versao):
    """A resposta que vale agora, ou `None` quando é preciso perguntar (FR-11912)."""
    ultima = (
        _por_publicacao(edital, versao).filter(versao=versao).order_by("-criado_em", "-id").first()
    )
    if ultima is None:
        return None
    vinculo = (
        ConvocacaoPublicada.objects.filter(
            convocacao=ultima, efeito=ConvocacaoPublicada.Efeito.CONVOCA
        )
        .select_related("publicacao")
        .first()
    )
    if vinculo is None:
        return LugarDaPublicacao(
            lugar=EXTERNO, item="", informado_por=ultima.criado_por, informado_em=ultima.criado_em
        )
    item = vinculo.publicacao.declaracao_do_veiculo
    # **Quem informou, e não quem reaproveitou**: a terceira convocação não troca o nome.
    origem = primeira_com_o_item(edital=edital, versao=versao, item=item) or vinculo.publicacao
    return LugarDaPublicacao(
        lugar=GPS,
        item=item,
        informado_por=origem.publicado_por,
        informado_em=origem.publicado_em,
        numero=origem.numero,
    )


def primeira_com_o_item(*, edital, versao, item):
    """A primeira publicação do Edital que declarou este item sob esta versão, ou `None`."""
    return (
        PublicacaoDeConvocados.objects.filter(
            edital=edital,
            declaracao_do_veiculo=item,
            convocacoes_publicadas__efeito=ConvocacaoPublicada.Efeito.CONVOCA,
            convocacoes_publicadas__convocacao__versao=versao,
        )
        .order_by("numero")
        .first()
        if item
        else None
    )


def mudou_depois_da_resposta(*, edital, versao):
    """Houve resposta, e o Edital foi retificado depois dela? (FR-11915)

    Só se pergunta quando não há resposta vigente.
    """
    return _por_publicacao(edital, versao).exclude(versao=versao).exists()


__all__ = [
    "EXTERNO",
    "GPS",
    "LugarDaPublicacao",
    "lugar_vigente",
    "mudou_depois_da_resposta",
    "primeira_com_o_item",
]
