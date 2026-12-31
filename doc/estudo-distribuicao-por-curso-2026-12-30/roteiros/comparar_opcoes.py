# Depois: o rodizio dentro do curso filtrado (A) e a alocacao com Perfis (B), pela mesma funcao de dominio de hoje.
# B e simulada dizendo ao rodizio que o par fora do alcance da alocacao e inelegivel, como o impedido ja e.
import random
from collections import Counter
from types import SimpleNamespace as NS
from processo_seletivo.avaliacoes.domain import rodizio
Q = {"PED": 180, "LET": 120, "MAT": 90, "INF": 150}
fila = [c for c, q in Q.items() for _ in range(q)]; random.Random(1).shuffle(fila)
ins = [NS(id=n, protocolo=f"{n:05d}", curso=c) for n, c in enumerate(fila)]
mem = [NS(id=f"{c}{k}", identity_subject=f"{c}{k}", cursos={c}) for c in Q for k in (1, 2)]
def rodar(i_, m_, fora=lambda i, m: False):
    imp = {(m.identity_subject, i.id) for i in i_ for m in m_ if fora(i, m)}
    pares, carga, faltou = rodizio.propor(previstas=1, inscricoes=i_, membros=m_, ocupacao={}, carga={}, impedidos=imp, ja_atribuidas=set(), ja_concluidas=set())
    return pares, carga, faltou
print("HOJE  :", (lambda r: (len(r[0]), "errados", sum(i.curso not in m.cursos for i, m in r[0]), dict(r[1])))(rodar(ins, mem)))
tot = []; cargas = {}
for c in Q:
    p, k, _ = rodar([i for i in ins if i.curso == c], [m for m in mem if c in m.cursos]); tot += p; cargas.update(k)
print("A     : 4 propostas,", len(tot), "errados", sum(i.curso not in m.cursos for i, m in tot), cargas)
p, k, f = rodar(ins, mem, lambda i, m: i.curso not in m.cursos)
print("B     : 1 proposta, ", len(p), "errados", sum(i.curso not in m.cursos for i, m in p), dict(k), "fora", len(f))
geral = mem + [NS(id="GERAL", identity_subject="GERAL", cursos=set(Q))]
p, k, f = rodar(ins, geral, lambda i, m: i.curso not in m.cursos)
print("B com 1 pessoa de todos os cursos:", dict(k))
p, k, f = rodar(ins, [m for m in mem if m.id not in ("MAT1", "MAT2")], lambda i, m: i.curso not in m.cursos)
print("B sem banca de Matematica: propostas", len(p), "fora", len(f), "|", Counter(x.motivo for x in f).most_common(1))
