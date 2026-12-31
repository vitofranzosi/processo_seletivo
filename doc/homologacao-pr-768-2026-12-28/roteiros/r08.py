"""Isolamento entre unidades e o que se vê de cada um."""
from hom import *

g=gestao(["apoio"],"silvia.moraes")
def corta(x): 
    t=x.texto(); k=t.find("da página de erro. "); return t[k+19:] if k>0 else t
print("CEFOR procurando")
o=sql("select i.protocolo,i.id,ci.id from inscricoes_inscricao i join identidade_candidateidentity ci on ci.subject=i.identity_subject where i.email='otavio.serrano@exemplo.test'")[0]
for q in ["Otávio","otavio.serrano","otavio.serrano@exemplo.test",cpf(141421356),o[0],"zzzz@nada.test"]: r=procurar(g,q); print(q,"|",corta(r)[:60],len(links(r)))
print("direto:",g.get(APOIO+"pessoas/"+o[2]).status, g.get(APOIO+"pessoas/00000000-0000-4000-8000-000000000000").status)
r=g.post(APOIO+f"pessoas/{o[2]}/inscricoes/{o[1]}/reenviar-confirmacao"); print("reenviar sem permissão",r.status)
for q in ["beatriz.duas@exemplo.test","nadia.nova@exemplo.tset","exemplo.tset","tadeu.outro","tadeu.outro@exemplo.test","nadia.quintela@"]:
    r=procurar(g,q); l=links(r); print("\n#",q,"|",corta(r)[:300]); 
    if l: print("   ",g.get(l[0]).texto()[:3600])
