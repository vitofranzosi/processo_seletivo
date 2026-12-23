"""A configuração da integração, lida a cada execução (210, FR-11421, FR-11422, D-011).

**O segredo é lido do arquivo agora, e não na subida.** Assim a troca do segredo (quickstart, §5)
não pede reinício, e ele nunca mora num módulo de settings que um `diffsettings` imprimiria.

**A recusa nomeia o item, e nunca o valor** (FR-11422): a mensagem vai ao diário do systemd e ao
alerta da operação, e o valor do segredo, ou mesmo o endereço, não tem o que fazer lá.

**O segredo segue a regra do ifes-ads**: o texto do arquivo sem os espaços das pontas, em UTF-8, com
pelo menos 32 bytes. O ifes-ads recusa o segredo curto como integração desligada, e o GPS tentaria
para sempre uma integração que nunca responde; aqui a recusa vem antes, e nomeia a causa.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings

TAMANHO_MINIMO_DO_SEGREDO = 32


class ConfiguracaoIncompleta(Exception):
    """A integração está ligada e falta algo para executar. A mensagem nomeia os itens."""


@dataclass(frozen=True)
class Configuracao:
    url: str
    segredo: bytes = field(repr=False)
    desde: datetime
    limite: int
    tempo_limite: float
    intervalos: tuple
    prazo: timedelta
    duracao_maxima: float


def ligada():
    return bool(getattr(settings, "INTEGRACAO_IFES_ADS", False))


def marco(valor):
    """O marco de início, ou `None` se não for ISO 8601 com fuso."""
    try:
        instante = datetime.fromisoformat(valor)
    except (TypeError, ValueError):
        return None
    return instante if instante.tzinfo is not None else None


def _segredo(caminho):
    """O segredo do arquivo, ou o motivo de não haver um. O motivo nunca traz o conteúdo."""
    if not caminho:
        return None, "não configurado"
    try:
        texto = Path(caminho).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return None, "arquivo ausente ou ilegível"
    segredo = texto.encode("utf-8")
    if not segredo:
        return None, "arquivo vazio"
    if len(segredo) < TAMANHO_MINIMO_DO_SEGREDO:
        return None, f"segredo com menos de {TAMANHO_MINIMO_DO_SEGREDO} bytes"
    return segredo, ""


def ler():
    """A configuração completa, `None` com a integração desligada, ou `ConfiguracaoIncompleta`."""
    if not ligada():
        return None
    faltam = []
    url = (getattr(settings, "INTEGRACAO_IFES_ADS_URL", "") or "").strip()
    if not url.startswith(("https://", "http://")):
        faltam.append("INTEGRACAO_IFES_ADS_URL (endereço http ou https)")
    segredo, motivo = _segredo(getattr(settings, "INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO", ""))
    if segredo is None:
        faltam.append(f"INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO ({motivo})")
    desde = marco(getattr(settings, "INTEGRACAO_IFES_ADS_DESDE", ""))
    if desde is None:
        faltam.append("INTEGRACAO_IFES_ADS_DESDE (ISO 8601 com fuso)")
    if faltam:
        raise ConfiguracaoIncompleta("; ".join(faltam))
    return Configuracao(
        url=url,
        segredo=segredo,
        desde=desde,
        limite=int(settings.INTEGRACAO_IFES_ADS_LIMITE_POR_EXECUCAO),
        tempo_limite=float(settings.INTEGRACAO_IFES_ADS_TEMPO_LIMITE_SEGUNDOS),
        intervalos=tuple(settings.INTEGRACAO_IFES_ADS_INTERVALOS),
        prazo=timedelta(hours=int(settings.INTEGRACAO_IFES_ADS_PRAZO_HORAS)),
        duracao_maxima=float(settings.INTEGRACAO_IFES_ADS_DURACAO_MAXIMA_SEGUNDOS),
    )


__all__ = [
    "Configuracao",
    "ConfiguracaoIncompleta",
    "TAMANHO_MINIMO_DO_SEGREDO",
    "ler",
    "ligada",
    "marco",
]
