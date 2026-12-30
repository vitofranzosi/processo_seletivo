"""Quantas edições manuais cada alternativa pede para ir do cronograma de um Edital ao de outro.

- mover tudo: reprogramar pela abertura e corrigir cada data que ainda difere;
- cascata: reprogramar e, na ordem do tempo, corrigir a primeira data que difere levando junto todas
  as que vêm depois dela (e o término junto do início); repetir até igualar.
- duração: digitar uma duração ou um intervalo por atividade, do zero."""
from statistics import median
from cronogramas import C

PARES = [("149/2024", "28/2026", "mesmo curso, edição seguinte"), ("28/2026", "35/2026", "outro curso, mesma família"),
         ("59/2026", "78/2026", "mesmo curso, vagas remanescentes"), ("125/2024", "58/2026", "mesma família, dois anos"),
         ("58/2026", "77/2026", "mesma família"), ("140/2025", "89/2026 (antes)", "mesma família, um ano"),
         ("146/2025", "14/2026", "mesma família"), ("89/2026 (antes)", "90/2026", "Editais irmãos"),
         ("89/2026 (antes)", "89/2026 (depois)", "atraso real do mesmo Edital")]


def pontos(c):
    return {(p, k): d.toordinal() for p, i, f in c for k, d in (("i", i), ("f", f)) if d}


def par(a, b):
    A, B = pontos(C[a]), pontos(C[b])
    com = [k for k in A if k in B]
    ini = ("INS", "i")
    d = B[ini] - A[ini]
    x = {k: A[k] + d for k in com}
    solto = sum(x[k] != B[k] for k in com)
    ordem = sorted(com, key=lambda k: (A[k], list(A).index(k)))
    n = 0
    for j, k in enumerate(ordem):
        if x[k] != B[k]:
            n += 1
            delta = B[k] - x[k]
            for m in ordem[j:]:
                x[m] += delta
    assert all(x[k] == B[k] for k in com)
    return len(com), solto, n


if __name__ == "__main__":
    print("par | datas em comum | mover tudo: corrigir | em cascata: corrigir")
    T = [0, 0, 0]
    for a, b, q in PARES:
        r = par(a, b)
        T = [s + t for s, t in zip(T, r)]
        print(f"{a} -> {b} ({q}) | {r[0]} | {r[1]} | {r[2]}")
    print("total", T)
    print("\npassos do atraso real 89/2026:")
    A, B = pontos(C["89/2026 (antes)"]), pontos(C["89/2026 (depois)"])
    print({f"{k[0]}.{k[1]}": B[k] - A[k] for k in A if B[k] != A[k]})
    dur = {}
    for n, c in C.items():
        if "depois" in n:
            continue
        for p, i, f in c:
            if f:
                dur.setdefault(p, []).append((f - i).days + 1)
        t = dict((p, (i, f)) for p, i, f in c)
        for nome, x, y in (("fim das inscrições → lista", "INS", "LISTA"), ("fim do recurso → resultado", "RECURSO", "RES_REC"),
                           ("fim do recurso da verificação → resultado", "RECURSO_V", "RES_V"), ("preliminar → início do recurso", "PRELIM", "RECURSO"),
                           ("sorteio → preliminar", "SORTEIO", "PRELIM"), ("lista → preliminar (títulos)", "LISTA", "PRELIM")):
            if x in t and y in t and not (nome.endswith("(títulos)") and "SORTEIO" in t):
                dur.setdefault(nome, []).append((t[y][0] - (t[x][1] or t[x][0])).days)
    print("\nem dias: menor, mediana, maior, n")
    for k, v in dur.items():
        print(f"  {k}: {min(v)} · {median(v):g} · {max(v)} (n={len(v)}) {sorted(v)}")
    # quantos Eventos são simultâneos (mesmo início de outro) e quantos períodos têm outro dentro
    sim = tot = 0
    for n, c in C.items():
        ini = [i for _, i, _ in c]
        sim += sum(ini.count(i) > 1 for i in ini)
        tot += len(c)
    print(f"\nEventos que começam no mesmo dia de outro: {sim} de {tot}")
