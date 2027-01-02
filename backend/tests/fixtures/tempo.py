"""Medir tempo num runner que divide a máquina com outros.

Em 01/01/2027, três testes de tempo falharam na CI sem ninguém ter mexido no que eles medem: 1,04 s,
1,4 s e 1,6 s contra um teto de 1 s. Um pico de lentidão passa; uma regressão se repete. Por isso
quem estoura o teto é medido de novo, e só falha quem o estoura em todas as vezes. O teto não muda.
"""

import time


def mais_rapida(fazer, *, teto, vezes=3):
    """O menor tempo de `fazer()`, e quantas vezes foi preciso medir até caber em `teto`."""
    menor, medidas = None, 0
    while medidas < vezes:
        inicio = time.perf_counter()
        fazer()
        durou = time.perf_counter() - inicio
        medidas += 1
        menor = durou if menor is None else min(menor, durou)
        if menor < teto:
            break
    return menor, medidas
