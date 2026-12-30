"""Se a resposta esclareceu a dúvida, dito por quem a leu (257).

**Só o Sim ou o Não, na própria troca** (FR-16108): sem identidade, sem instante e sem comentário. A
última resposta vale. O nome não é "avaliação" porque ela, neste app, é a dos casos do piloto.

**A conversa vem da sessão, e nunca do pedido** (FR-16109). Do pedido vem o identificador da troca,
e não a ordem dela: com duas abas, "Nova conversa" numa delas troca a conversa da sessão, e a
resposta 2 da outra aba seria a resposta 2 da conversa errada.
"""

from __future__ import annotations

import uuid

from processo_seletivo.duvidas.domain.estruturas_do_piloto import ESTADOS_MOSTRADOS, PAGINA
from processo_seletivo.duvidas.models import TrocaDoPiloto

VALORES = {"sim": True, "nao": False}


def registrar(*, edital_id, conversa, troca, valor) -> int | None:
    """A ordem da troca marcada, ou `None` quando não há o que marcar.

    Sem recusa em palavras: só chega aqui com valor, resposta ou conversa errados quem forjou o
    pedido ou trocou de conversa noutra aba, e nos dois casos a página volta como está.
    """
    if not conversa or valor not in VALORES:
        return None
    try:
        identificador = uuid.UUID(str(troca))
    except ValueError:
        return None
    alvo = TrocaDoPiloto.objects.filter(
        pk=identificador,
        conversa=conversa,
        edital_id=edital_id,
        origem=PAGINA,
        estado__in=ESTADOS_MOSTRADOS,
    )
    if not alvo.update(esclareceu=VALORES[valor]):
        return None
    return alvo.values_list("ordem", flat=True).first()
