"""Em que estado está cada evento, e quando ele pode ser tentado de novo (210, data-model, D-006).

**Derivado, e nunca coluna**, como nos avisos da `066`: as tabelas são append-only, e um estado
gravado exigiria `UPDATE`. Entregue, aguardando, em falha e liberado saem das tentativas, dos
resultados, das liberações e do relógio.

**O prazo de entrega conta da primeira tentativa, ou da última liberação** (D-006), e não do ato:
uma integração desligada por uma semana não expira nada ao religar (FR-11421). A escada de
intervalos recomeça com o prazo, porque a liberação é a operação dizendo que a causa foi corrigida.

Funções puras: nada aqui consulta o banco ou lê o relógio sozinho.
"""

from dataclasses import dataclass
from datetime import timedelta

from processo_seletivo.integracao_ifes_ads.domain import nomes


@dataclass(frozen=True)
class Tentativa:
    numero: int
    iniciada_em: object
    resultado: str | None = None
    registrado_em: object = None
    proxima_em: object = None


def inicio_do_prazo(tentativas, *, liberado_em):
    """A primeira tentativa, ou a última liberação. `None` antes de qualquer tentativa."""
    if liberado_em is not None:
        return liberado_em
    return tentativas[0].iniciada_em if tentativas else None


def tentativas_no_prazo(tentativas, *, liberado_em):
    """As tentativas que contam para a escada: as feitas desde o início do prazo."""
    inicio = inicio_do_prazo(tentativas, liberado_em=liberado_em)
    if inicio is None:
        return []
    return [t for t in tentativas if t.iniciada_em >= inicio]


def depois_da_temporaria(*, feitas_no_prazo, registrado_em, inicio_do_prazo, intervalos, prazo):
    """Quando a próxima tentativa pode começar, ou `None` se ela cairia depois do prazo (FR-11416).

    `feitas_no_prazo` conta a tentativa que acaba de falhar. A primeira falha espera o primeiro
    intervalo, a segunda o segundo, e o último se repete. `None` é a expiração: quem grava registra
    `expirado` no lugar da temporária.
    """
    passo = intervalos[min(max(feitas_no_prazo, 1), len(intervalos)) - 1] if intervalos else 0
    proxima = registrado_em + timedelta(minutes=passo)
    if proxima > inicio_do_prazo + prazo:
        return None
    return proxima


def estado(tentativas, *, liberado_em, agora):
    """O estado de um evento pelo data-model. `tentativas` vem em ordem de número."""
    if not tentativas:
        return nomes.NOVO
    ultima = tentativas[-1]
    if ultima.resultado is None:
        return nomes.EM_TENTATIVA
    if ultima.resultado in nomes.ENTREGUES:
        return nomes.ENTREGUE
    if ultima.resultado in nomes.TEMPORARIAS:
        return nomes.ELEGIVEL if ultima.proxima_em <= agora else nomes.AGUARDANDO
    if liberado_em is not None and liberado_em > ultima.registrado_em:
        return nomes.ELEGIVEL
    return nomes.EM_FALHA


#: Os estados de quem ainda vai ser entregue sem ninguém intervir.
PENDENTES = (nomes.NOVO, nomes.EM_TENTATIVA, nomes.AGUARDANDO, nomes.ELEGIVEL)


__all__ = [
    "PENDENTES",
    "Tentativa",
    "depois_da_temporaria",
    "estado",
    "inicio_do_prazo",
    "tentativas_no_prazo",
]
