# Quanto o rodizio encaminha a banca errada. `propor_rodizio` nao grava; a parte em escala cheia usa a
# propria funcao de dominio (`rodizio.propor`), com objetos em memoria.
import json, random
from collections import Counter
from types import SimpleNamespace as NS
from django.utils import timezone
from processo_seletivo.avaliacoes.application import distribuicao as d
from processo_seletivo.avaliacoes.domain import rodizio
from processo_seletivo.comissoes.models import MembroComissao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.domain import Actor
I = json.load(open("/private/tmp/claude-501/estudo-cursos/ids.json"))
ed = Edital.objects.get(pk=I["edital"]); ator = Actor(I["marta"], "cefor", frozenset())
curso = {v: k for k, v in I["perfis"].items()}; banca = {m: c for c, ms in I["bancas"].items() for m in ms}
from uuid import UUID
prova = UUID(I["etapas"]["Prova didática"])
print("INSCRITOS", Counter(curso[str(p)] for p in Inscricao.objects.filter(edital=ed).values_list("profile_id", flat=True)))
todos = [UUID(m) for ms in I["bancas"].values() for m in ms]
_, _, pares, _, fora, _ = d._plano_do_rodizio(ed.processo, ed, prova, todos, instante=timezone.now(), ator=ator)
t = Counter((curso[str(i.profile_id)], banca[str(m.id)]) for i, m in pares)
print("RODIZIO NO BANCO, 8 pessoas:", len(pares), "pares; na banca certa", sum(n for (a, b), n in t.items() if a == b))
for a in I["perfis"]: print("  ", a, {b: t[(a, b)] for b in I["bancas"]})
for cod, ms in I["bancas"].items():
    _, _, pares, *_ = d._plano_do_rodizio(ed.processo, ed, prova, [UUID(m) for m in ms], instante=timezone.now(), ator=ator)
    t = Counter(curso[str(i.profile_id)] for i, _ in pares); print(f"RODIZIO SO COM A BANCA {cod}: recebe {len(pares)} — {dict(t)}")

def cheia(previstas, por_banca, semente, cotas=(180, 120, 90, 150)):
    cods = ["PED", "LET", "MAT", "INF"]
    fila = [c for c, q in zip(cods, cotas) for _ in range(q)]; random.Random(semente).shuffle(fila)
    ins = [NS(id=n, protocolo=f"{n:05d}", curso=c) for n, c in enumerate(fila)]
    membros = [NS(id=f"{c}{k}", identity_subject=str(random.Random(f"{semente}{c}{k}").random()), banca=c) for c in cods for k in range(por_banca)]
    pares, *_ = rodizio.propor(previstas=previstas, inscricoes=ins, membros=membros, ocupacao={}, carga={}, impedidos=set(), ja_atribuidas=set(), ja_concluidas=set())
    por_ins = {}
    for i, m in pares: por_ins.setdefault(i.id, []).append(i.curso == m.banca)
    return len(pares), sum(i.curso != m.banca for i, m in pares), sum(all(v) for v in por_ins.values()), sum(not any(v) for v in por_ins.values())
print("ESCALA CHEIA 180/120/90/150 (10 ordens de protocolo sorteadas)")
for previstas, por_banca in ((1, 2), (2, 2), (3, 3)):
    r = [cheia(previstas, por_banca, s) for s in range(10)]
    print(f"  {previstas} avaliacao(oes) por inscricao, {por_banca} pessoas por banca: total {r[0][0]}; errados min {min(x[1] for x in r)} max {max(x[1] for x in r)} media {sum(x[1] for x in r)/10:.0f} ({sum(x[1] for x in r)/10/r[0][0]:.0%}); inscricoes inteiras na banca certa, media {sum(x[2] for x in r)/10:.0f} de 540; sem ninguem do curso, media {sum(x[3] for x in r)/10:.0f}")
