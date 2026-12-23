"""O `id_evento`: o mesmo para o mesmo fato, em toda tentativa (FR-11412, D-005).

**UUIDv5, e não UUIDv4 gravado.** Determinístico, ele faz duas descobertas do mesmo ato colidirem na
chave primária de `EventoDeConversao` em vez de criarem dois eventos, e é ele que o ifes-ads usa
para responder `ja_recebido` à repetição.

**O namespace é constante e nunca muda.** O texto dele é só um nome, e não uma rota: nenhuma
requisição vai a esse endereço, e a rota do ifes-ads pode mudar sem tocar nele. O `id_evento` fica
gravado na descoberta, e por isso trocar o namespace não mudaria os eventos já registrados. O risco
é o ato **descoberto de novo** depois de entregue, por exemplo numa restauração do banco do GPS a
partir de um backup anterior ao envio: com o mesmo namespace ele volta com o mesmo `id_evento`, e o
ifes-ads responde `ja_recebido`; com outro, o ifes-ads o contaria duas vezes. Mudar o esquema, se um
dia for preciso, é um `v2` combinado com o ifes-ads.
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
