"""O que a equipe lê, por papel, para as pessoas de r01-r04."""
from hom import *
g=gestao(["apoio"],"silvia.moraes")
for q in ["gmial","osvaldo.leite","dirce","vera.mac","iara.fontes","iara.fontes@exemplo.test","Tadeu","lucia taveira","Lúcia Taveira","F8UEB75K","f8ue b75k","cefor-c26r1p03","15","SIM02","159.265"]:
    r=procurar(g,q); print("\n#",q,"=>",r.texto()[r.texto().find("página de erro.")+16:][:700]); print("  ",len(links(r)))
