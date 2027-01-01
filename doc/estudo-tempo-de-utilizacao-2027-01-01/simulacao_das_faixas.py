"""As faixas do tempo decorrido, e o que o arredondamento de hoje faz com elas.

**As pessoas são supostas.** O ponto de partida é o piso contado por `esforco_minimo.py` (91 s para
quem é novo, 31 s para quem já está conectado, com mais dois documentos de 10 s), multiplicado por
um ritmo humano de mediana 2,5, mais a espera do código e as pausas. Rode com `python3`.
"""

import json
import math
import random
import sys

LIMITES = (1, 2, 3, 5, 10, 15, 30, 60, 1440)


def hoje(segundos):
    """`leitura.arredondar` da 266: o múltiplo mais próximo, sobre o minuto já truncado."""
    minutos = int(segundos // 60)
    passo = 5 if minutos < 60 else 60 if minutos < 48 * 60 else 24 * 60
    return (minutos + passo // 2) // passo * passo


def proposto(segundos):
    """Sempre para cima: de minuto em minuto até 5, de 5 em 5 até uma hora, depois hora e dia."""
    minutos = math.ceil(segundos / 60)
    passo = 1 if minutos <= 5 else 5 if minutos <= 60 else 60 if minutos <= 1440 else 1440
    return math.ceil(minutos / passo) * passo


def pessoa(r, nova):
    trabalho = (91 + 20 if nova else 31 + 20) * r.lognormvariate(math.log(2.5), 0.45)
    espera = r.uniform(10, 60) if nova else 0
    sorte = r.random()
    pausa = 0
    if sorte < 0.12:
        pausa = r.uniform(3, 40) * 60
    elif sorte < 0.20:
        pausa = r.uniform(1, 10) * 3600
    elif sorte < 0.25:
        pausa = r.uniform(20, 90) * 3600
    return trabalho + espera + pausa


def acumulado(tempos, limite, conta):
    return sum(conta(t) <= limite for t in tempos) / len(tempos)


r = random.Random(272)
novas = [pessoa(r, True) for _ in range(60_000)]
recorrentes = [pessoa(r, False) for _ in range(40_000)]
todas = novas + recorrentes
for s in todas:
    for limite in LIMITES:
        assert (s / 60 <= limite) == (proposto(s) <= limite), "a faixa proposta errou o limite"
print("| Até | De verdade | Com o arredondamento de hoje | Primeiro acesso | Cadastro completo |")
for limite in LIMITES:
    nome = "24 h" if limite == 1440 else "1 h" if limite == 60 else f"{limite} min"
    colunas = (
        acumulado(todas, limite, lambda s: s / 60),
        acumulado(todas, limite, hoje),
        acumulado(novas, limite, lambda s: s / 60),
        acumulado(recorrentes, limite, lambda s: s / 60),
    )
    print(f"| {nome} | " + " | ".join(f"{100 * c:.0f}%" for c in colunas) + " |")
if len(sys.argv) > 1:
    amostra = {"novas": novas[:120], "recorrentes": recorrentes[:80]}
    json.dump(amostra, open(sys.argv[1], "w"))
