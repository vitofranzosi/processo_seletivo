"""Como o método erra, em volume. **Todas as distribuições são supostas**: nada aqui mede candidato.

Rode com `python3 simulacao_em_volume.py`. Cada pessoa tem passos de trabalho; antes de cada um pode
haver uma pausa curta (3 a 40 minutos) ou longa (uma hora a três dias e meio).
"""

import random
import statistics as st

LIMITES = (10, 15, 20, 30, 60)
GENTE = {
    # nome: (chance de pausa longa por passo, de pausa curta, de ser lento, minutos do formulário)
    "Quase todos de uma vez": (0.02, 0.02, 0.1, (2, 3, 4)),
    "Metade interrompe": (0.07, 0.03, 0.1, (2, 3, 4)),
    "Muitas pausas curtas": (0.03, 0.12, 0.1, (2, 3, 4)),
    "Muita gente lenta": (0.04, 0.04, 0.5, (2, 3, 4)),
    "Formulário longo, salvo uma vez": (0.02, 0.02, 0.1, (12, 18, 25)),
}


def pessoa(r, longa, curta, lento, formulario):
    passos = [1, 1.5, 2.5, 1, r.choice(formulario), *[1.5] * r.choice([1, 2, 3, 4]), 1.5]
    ritmo = r.lognormvariate(0, 0.35) * (2.2 if r.random() < lento else 1)
    uso, intervalos = 0, []
    for passo in passos:
        trabalho = parado = passo * ritmo * r.lognormvariate(0, 0.4)
        if r.random() < curta:
            parado += r.uniform(3, 40)
        elif r.random() < longa:
            parado += r.choice([r.uniform(60, 600), r.uniform(1200, 5000)])
        uso += trabalho
        intervalos.append(parado)
    return uso, intervalos


def estimar(intervalos, limite):
    return sum(i for i in intervalos if i <= limite)


def mediana(gente, limite=None):
    return st.median(g[0] if limite is None else estimar(g[1], limite) for g in gente)


colunas = " | ".join(f"até {x}" for x in LIMITES)
print(f"| Quem | Uso real | Decorrido | {colunas} | 30 pessoas: erro que nos favorece |")
for nome, parametros in GENTE.items():
    r = random.Random(271)
    gente = [pessoa(r, *parametros) for _ in range(20_000)]
    linha = [mediana(gente), st.median(sum(g[1]) for g in gente)]
    linha += [mediana(gente, x) for x in LIMITES]
    # O erro que favoreceria o GPS: o uso real passa do limite de cima, por mais de três minutos.
    turmas = [gente[i : i + 30] for i in range(0, 19_980, 30)]
    passou = sum(mediana(turma) > mediana(turma, 60) + 3 for turma in turmas)
    numeros = " | ".join(f"{n:.0f}" for n in linha)
    print("|", nome, "|", numeros, "|", f"{100 * passou / len(turmas):.0f}%", "|")
