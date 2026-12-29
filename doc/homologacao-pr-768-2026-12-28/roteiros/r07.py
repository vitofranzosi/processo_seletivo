from hom import *
g=gestao(["apoio"],"silvia.moraes")
for q in ["Nádia Barros","Barros Nádia","nádia quintela","NÁDIA","Nadia Quintela"]:
    print(q, len(links(procurar(g,q))))
for q in ["olavo.pires","osvaldo.leite","dirce","vera.mac","iara.fontes@exemplo.test","cefor-c26r1p03","F8UEB75K"]:
    r=procurar(g,q); l=links(r)[0]; print("\n#",q,l,"\n",g.get(l).texto())
