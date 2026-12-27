"""O que mudou entre duas leituras da mesma lista (229). Função pura: não consulta e não escreve.

**Separa quem mudou de quem foi empurrado.** Uma nota que entra no alto da lista desloca dezenas de
pessoas uma posição, e nomeá-las todas esconderia a única que mudou. Só é nomeado quem mudou de
nota, entrou, saiu, ou trocou de lado na faixa; o resto é uma contagem.
"""

ENTRA, SAI = "entra", "sai"


def comparar(antes, agora, *, ate_antes=None, ate_agora=None):
    """`{"pessoas": [...], "so_de_posicao": n}` entre dois `{id: (posição ou None, nota ou None)}`.

    `ate_antes` e `ate_agora` são a última posição da faixa em cada leitura. Sem uma das duas não há
    lado a comparar: a faixa que só existe agora não tirou ninguém de lugar nenhum.
    """
    com_faixa = ate_antes is not None and ate_agora is not None
    pessoas, empurradas = [], 0
    for chave in antes.keys() | agora.keys():
        era, ficou = antes.get(chave), agora.get(chave)
        dentro_antes = com_faixa and _na_faixa(era, ate_antes)
        dentro_agora = com_faixa and _na_faixa(ficou, ate_agora)
        lado = None if dentro_antes == dentro_agora else ENTRA if dentro_agora else SAI
        propria = _estado(era) != _estado(ficou)
        if not propria and lado is None:
            empurradas += era[0] != ficou[0]
            continue
        pessoas.append(
            {"id": chave, "antes": era, "agora": ficou, "lado": lado, "propria": propria}
        )
    pessoas.sort(key=lambda p: (_posicao(p["agora"]), _posicao(p["antes"]), p["id"]))
    return {"pessoas": pessoas, "so_de_posicao": empurradas}


def quem_passou(chave, antes, agora):
    """`(passaram à frente, deixaram de estar à frente)` de uma pessoa, entre as duas leituras."""
    a, b = _posicao(antes.get(chave)), _posicao(agora.get(chave))
    frente_antes = {k for k, v in antes.items() if _posicao(v) < a}
    frente_agora = {k for k, v in agora.items() if _posicao(v) < b}
    return frente_agora - frente_antes, frente_antes - frente_agora


def _estado(lido):
    """O que é da própria pessoa: estar no cálculo, ter posição, e a nota. A posição, não."""
    return None if lido is None else (lido[0] is None, lido[1])


def _posicao(lido):
    return lido[0] if lido is not None and lido[0] is not None else float("inf")


def _na_faixa(lido, ate):
    return _posicao(lido) <= ate


__all__ = ["ENTRA", "SAI", "comparar", "quem_passou"]
