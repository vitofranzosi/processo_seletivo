"""As páginas de convocação, recurso, equipe e cancelada, como Gestor."""
from hom import *
E="@treinamento.exemplo.test"
g=gestao(["gestor"],"gustavo.nogueira")
def pagina(q,n=0,de="Inscrições e o que",ate="Linha do tempo"):
    r=procurar(g,q); l=links(r); t=g.get(l[n]).texto(); print("\n#",q,"|",t[t.find("Em resumo"):t.find("Consegue")][:500]); print("  ",t[t.find(de):t.find(ate)][:1900])
for q in ["cefor-c12r1p01"+E,"cefor-c12r1p02"+E,"cefor-c12r1p03"+E,"cefor-c26r1p01"+E,"cefor-c26r1p02"+E,"cefor-c08r1p06"+E,"cefor-c09r1p05"+E,"lucia.taveira"]: pagina(q)
