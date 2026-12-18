"""O "Em seguida" depois de um ato: o que vem, quem age e a volta (198, FR-10002 a FR-10005).

**O Centro recortado, e não derivação nova** (D-002 da `198`). Depois de um ato, a pessoa perguntava
"e agora, quem faz o quê?", e só as telas do marco (`127`, `139`) e a decisão de recurso (U1)
respondiam. A resposta já existe: é o que o Centro mostraria naquele instante, pela composição que
`em_aberto` monta para telas de ato. Aqui só se recorta (a frente que o ato move), se limita (três,
e o resto no Centro) e se acrescenta a volta. Nenhuma tela escreve à mão o próximo passo, e nada se
grava: nem o passo, nem de onde a pessoa veio (D-004).

**Um callable, e não o valor**, como o `_proximo_nesta_lista` da `127`: a derivação do Edital custa
o que o Centro custa, e só a paga quem acabou de praticar um ato — o modelo só o lê dentro do bloco
de sucesso. A view o entrega só quando houve ato; abrir a tela não paga nada (SC-3806).
"""

from dataclasses import dataclass

from django.urls import reverse

#: Quantas providências o bloco mostra (FR-10003). O resto está no Centro, a um clique: repetir a
#: lista inteira em cada tela de ato faria do bloco um segundo Centro, e enterraria a primeira.
LIMITE = 3


@dataclass(frozen=True)
class Retorno:
    itens: tuple
    mais: int
    centro: str
    #: "sobre recursos e resultados": a frente da frase do vazio, quando há recorte (FR-10004).
    frente: str = ""
    #: `(complemento, url)` da volta à lista da própria tela: ("aos recursos do Edital", "/…").
    lista: tuple | None = None


def em_seguida(edital, ator, *, naturezas=None, frente="", lista=None):
    """O "Em seguida" deste Edital, para ler depois de um ato. Devolve um callable."""

    def ler():
        from processo_seletivo.interface import em_aberto

        itens = em_aberto.do_edital(edital, ator, naturezas=naturezas)
        return Retorno(
            itens=tuple(itens[:LIMITE]),
            mais=max(len(itens) - LIMITE, 0),
            centro=reverse("interface:detalhe", args=[edital.id]),
            frente=frente,
            lista=lista,
        )

    return ler


def depois_do_ato(houve, edital, ator, **recorte):
    """`em_seguida` só quando `houve` um ato nesta resposta; `None` na abertura da tela."""
    return em_seguida(edital, ator, **recorte) if houve else None
