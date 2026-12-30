"""Lado a lado: o que o portal diz à pessoa ("Sua situação") e o que o Apoio diz a quem atende."""
from hom import *
import sys
nova_rede(); a=gestao(["apoio"],"silvia.moraes")
lista=sys.argv[1:]
for q in lista:
    n,p=q.split(":"); mail,i=sql(f"select i.email,i.id from inscricoes_inscricao i join processos_edital e on e.id=i.edital_id where e.number='{n}' and i.email like 'cefor-%{p}@%' and e.institution_scope='cefor'")[0]
    k=Candidato(mail); k.entrar(); t=k.get(f"/selecoes/inscricoes/{i}/acompanhamento").texto(); s=t[t.find("Sua situação"):][:520]
    r=procurar(a,mail); u=[x for x in links(r) if 'pessoas/' in x][0]; t=a.get(u).texto(); b=t[t.find("Edital "+n):]; b=b[b.find("protocolo"):b.find("Resposta sugerida")]
    print(f"### {q}\nPORTAL {s}\nAPOIO  {b[27:]}\n")
