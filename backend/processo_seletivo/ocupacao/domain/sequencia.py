"""A sequência de convocação e o consumo das posições, puros (184).

**Nada aqui toca banco**, pela razão de `apuracao.py`: o que o ato decide tem de ser testável
alimentando a função com o que ele leu.

**A posição consumida é a de menor número livre** (FR-8608, D-005). O desfazimento devolve
posições do meio da sequência, e o acréscimo seguinte as consome antes de avançar: a sequência
nunca salta nem repete posição. A consequência, que a conferência 1 do `research.md` mede, é que
**o total líquido não determina a distribuição** — o mesmo líquido tem outra repartição enquanto
a posição devolvida não for consumida de novo. A equivalência entre acréscimos fracionados e o
único vale entre históricos equivalentes, e não por aritmética do total.

**O recorte é a identidade da Modalidade, em texto**, com `""` para a linha geral (FR-8601). Quem
converte em `lista_id` é a aplicação.
"""

from processo_seletivo.ocupacao.domain import nomes


def consumidas(registros):
    """As posições consumidas: as dos acréscimos menos as dos desfazimentos.

    `registros` são `(especie, posicoes)`, na ordem do registro. Linha da `097`, sem posições,
    não consome nada.

    **Por contagem, e não por diferença de conjuntos.** A posição devolvida volta a ser consumida
    pelo acréscimo seguinte, e então aparece duas vezes como tomada e uma como devolvida. A
    diferença de conjuntos a daria livre para sempre — e o acréscimo seguinte a consumiria pela
    segunda vez, pondo duas vagas no recorte de uma posição só. *Foi a primeira versão desta
    função.*
    """
    saldo = {}
    for especie, posicoes in registros:
        sinal = 1 if especie == nomes.ACRESCIMO else -1
        for posicao in posicoes or ():
            saldo[int(posicao)] = saldo.get(int(posicao), 0) + sinal
    return {posicao for posicao, vezes in saldo.items() if vezes > 0}


def proximas(ja_consumidas, quantidade, *, comprimento, regra):
    """As `quantidade` posições livres de menor número — ou menos, se a sequência encerra.

    Com `ENCERRA`, nenhuma posição passa de `comprimento`, e quem chama compara o tamanho da lista
    com o pedido para recusar com `sequencia_esgotada`. Com `RECOMECA`, a lista tem sempre o tamanho
    pedido.
    """
    escolhidas, posicao = [], 1
    limite = int(comprimento) if regra == nomes.ENCERRA else None
    while len(escolhidas) < int(quantidade):
        if limite is not None and posicao > limite:
            break
        if posicao not in ja_consumidas:
            escolhidas.append(posicao)
        posicao += 1
    return escolhidas


def restantes(ja_consumidas, *, comprimento, regra):
    """Quantas posições ainda há para consumir — `None` quando a sequência recomeça."""
    if regra != nomes.ENCERRA:
        return None
    return sum(1 for posicao in range(1, int(comprimento) + 1) if posicao not in ja_consumidas)


def recorte_da_posicao(posicoes_da_sequencia, posicao):
    """O recorte da k-ésima posição. Depois da última, volta à primeira (FR-8603)."""
    lista = list(posicoes_da_sequencia)
    return lista[(int(posicao) - 1) % len(lista)]


def destinacao(posicoes_da_sequencia, posicoes):
    """`{recorte: [posições]}`, na ordem em que cada recorte aparece pela primeira vez."""
    destino = {}
    for posicao in posicoes:
        destino.setdefault(recorte_da_posicao(posicoes_da_sequencia, posicao), []).append(posicao)
    return destino


def devolvidas(do_lote, ja_devolvidas, quantidade):
    """As `quantidade` maiores posições do lote ainda não devolvidas, da última para a primeira.

    Devolver as do **acréscimo citado** é a D-005, decidida pelo usuário: devolver sempre as últimas
    do Perfil tiraria vaga de um recorte que o desfazimento não citou.
    """
    livres = sorted((int(p) for p in do_lote if int(p) not in set(ja_devolvidas)), reverse=True)
    return livres[: int(quantidade)]


def posicoes_alteradas(anterior, nova, ja_consumidas, *, regra_nova):
    """As posições consumidas cujo recorte a sequência nova mudaria (FR-8605).

    Com a nova encerrando antes de uma posição consumida, a posição deixaria de existir — e é
    alteração também.
    """
    alteradas = []
    for posicao in sorted(ja_consumidas):
        if regra_nova == nomes.ENCERRA and posicao > len(nova):
            alteradas.append(posicao)
            continue
        if recorte_da_posicao(anterior, posicao) != recorte_da_posicao(nova, posicao):
            alteradas.append(posicao)
    return alteradas


PENDENTE = "pendente"
CONFIRMADA = "confirmada"


def conflitos(antes, depois, chamadas):
    """Quem passa a ser titular de um recorte tendo chamada noutro (FR-8632, D-007).

    `antes` e `depois` são `{recorte: [chave da inscrição]}`; `chamadas`, `{chave: [(recorte,
    estado)]}`, com estado `pendente` ou `confirmada`. **Só quem entra** na janela conta: o
    conflito que já existia antes do ato não é produzido por ele, e recusar por ele bloquearia um
    acréscimo sem relação com o caso.
    """
    achados = []
    for recorte, titulares in depois.items():
        anteriores = set(antes.get(recorte, ()))
        for chave in titulares:
            if chave in anteriores:
                continue
            for outro, estado in chamadas.get(chave, ()):
                if outro != recorte:
                    achados.append(
                        {
                            "inscricao": chave,
                            "recorte": recorte,
                            "chamadaEm": outro,
                            "estado": estado,
                        }
                    )
    return achados


__all__ = [
    "CONFIRMADA",
    "PENDENTE",
    "conflitos",
    "consumidas",
    "destinacao",
    "devolvidas",
    "posicoes_alteradas",
    "proximas",
    "recorte_da_posicao",
    "restantes",
]
