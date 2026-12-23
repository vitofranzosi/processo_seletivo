"""O `id_evento`: o mesmo para o mesmo fato, em toda tentativa (FR-11412, D-005).

**UUIDv5, e não UUIDv4 gravado.** Determinístico, ele faz duas descobertas do mesmo ato colidirem na
chave primária de `EventoDeConversao` em vez de criarem dois eventos, e é ele que o ifes-ads usa
para responder `ja_recebido` à repetição.

**O namespace é constante e nunca muda.** Trocá-lo mudaria o `id_evento` de todo ato ainda não
entregue, e o ifes-ads contaria de novo o que já contou.
"""

import uuid

NAMESPACE_CONVERSOES = uuid.uuid5(uuid.NAMESPACE_URL, "https://gps.ifes.edu.br/conversoes/v1")

# O Edital tem duas origens, e o prefixo as separa: o id de uma versão e o de um ato administrativo
# nunca coincidem, mas o custo de garantir é uma palavra.
_PREFIXO_DA_ORIGEM = {"versao_consolidada": "versao:", "ato_administrativo": "ato:"}


def id_evento(*, tipo, tipo_origem, origem_id):
    identidade = f"{_PREFIXO_DA_ORIGEM.get(tipo_origem, '')}{origem_id}"
    return uuid.uuid5(NAMESPACE_CONVERSOES, f"{tipo}:{identidade}")


__all__ = ["NAMESPACE_CONVERSOES", "id_evento"]
