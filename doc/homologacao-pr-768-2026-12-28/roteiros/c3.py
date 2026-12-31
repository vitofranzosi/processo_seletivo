from hom import *
a=gestao(["apoio"],"silvia.moraes")
print("B-3 Beatriz, vista do Cefor:"); t=a.get([x for x in links(procurar(a,"beatriz.duas@exemplo.test")) if "pessoas" in x][0]).texto()
i=t.find("Mensagens que o GPS"); print("  ",t[i:i+900])
print("452:"); 
for l in links(procurar(a,"dirce.campos@exemplo.test")): t=a.get(l).texto(); print("  ",l,t[:1200])
