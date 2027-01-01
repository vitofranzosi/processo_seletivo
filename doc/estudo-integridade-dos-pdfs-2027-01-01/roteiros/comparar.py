"""Cruza o que cada conferência diz com o que os quatro visualizadores mostram.

uso: python comparar.py <amostra> <vistas.json> <saida.json>

  falso positivo   recusou um arquivo que algum visualizador mostra inteiro
  falso negativo   disse "ok" de um arquivo que nenhum visualizador mostra
  calou            disse "ok" de um arquivo que perdeu conteúdo, ou que só parte deles mostra
"""

import collections
import json
import sys
import time
from pathlib import Path

from conferencias import TODAS


def verdade(motores):
    vistos = [m["ve"] for m in motores.values()]
    if set(vistos) == {"nada"}:
        return "ninguém mostra"
    if set(vistos) == {"inteiro"}:
        return "todos mostram inteiro"
    return "mostram em parte, ou só alguns"


def principal(amostra, vistas, destino):
    vistas = json.loads(Path(vistas).read_text())
    quadro = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    tempos, arquivos = collections.defaultdict(list), {}
    for nome, motores in vistas.items():
        b = (Path(amostra) / f"{nome}.pdf").read_bytes()
        grupo = nome.split("/")[0]
        classe = "legítimo" if grupo == "legitimo" else verdade(motores)
        if grupo == "estranho" and classe == "todos mostram inteiro":
            classe = "fora do comum, e todos mostram inteiro"
        linha = {"classe": classe, "ve": {m: r["ve"] for m, r in motores.items()}}
        for conferencia, funcao in TODAS.items():
            comeco = time.perf_counter()
            veredito, motivo = funcao(b)
            tempos[conferencia].append((time.perf_counter() - comeco) * 1000)
            quadro[conferencia][classe][veredito] += 1
            linha[conferencia] = f"{veredito}: {motivo}" if motivo else veredito
        arquivos[nome] = linha
    resumo = {
        "arquivos por classe": collections.Counter(a["classe"] for a in arquivos.values()),
        "vereditos": quadro,
        "mediana em ms": {c: round(sorted(t)[len(t) // 2], 2) for c, t in tempos.items()},
    }
    Path(destino).write_text(
        json.dumps({"resumo": resumo, "arquivos": arquivos}, indent=1, ensure_ascii=False)
    )
    print(json.dumps(resumo, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    principal(*sys.argv[1:])
