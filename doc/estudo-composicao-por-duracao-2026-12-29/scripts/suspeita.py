"""A regra da data suspeita (244, D-003) nos cronogramas do estudo e nas oito extrações."""
import sys,json,glob
from datetime import date
from pathlib import Path
R=str(Path(__file__).resolve().parents[2])+'/'
sys.path.insert(0,R+'estudo-composicao-por-duracao-2026-12-29/scripts'); sys.dont_write_bytecode=True
from cronogramas import C
def viz(l):
    o=[]
    for i,(n,d) in enumerate(l):
        v=[abs((d-l[j][1]).days) for j in ((1,2) if i==0 else (i-1,i-2) if i==len(l)-1 else (i-1,i+1)) if 0<=j<len(l)]; o.append((min(v),n))
    return o
print('estudo: maior distância ao vizinho mais próximo',max((max(viz([(p,i) for p,i,f in c])),k) for k,c in C.items()))
for f in sorted(glob.glob(R+'biblioteca-de-modelos-2026-12-16/extracoes/*.json')):
    l=[(e['descricao'][:40]+('*' if e['periodo_de_inscricao'] else ''),date.fromisoformat(e['inicio']['data'])) for e in json.load(open(f))['cronograma'] if 'data' in e['inicio']]
    v=viz(l); print(f[-16:-5],'máx',max(v)[0],[x for x in v if x[0]>180])
