from hom import *
a=gestao(["apoio"],"silvia.moraes")
def ab(l): return a.get(l).texto()
print("A3 duas contas"); 
for l in links(procurar(a,cpf(271828182))): t=ab(l); print("  ",re.search(r"Há outra conta.{0,230}",t).group(0) if "Há outra conta" in t else "SEM AVISO: "+t[:150])
l=links(procurar(a,"tadeu.outro@exemplo.test")); print("  pela conta nova:",re.search(r"Há outra conta.{0,160}",ab(l[0])).group(0))
print("A4", [ab(x).split("O que pode ter acontecido")[1][:420] for x in links(procurar(a,"nadia.nova@exemplo.tset"))])
for q in ("Nádia Quintela","Nadia Quintela","quintela nadia","NÁDIA BARROS","Nádia Barros"): print("A6",q,len([x for x in links(procurar(a,q)) if "pessoas/" in x]))
