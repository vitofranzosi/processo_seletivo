from hom import *
E="@treinamento.exemplo.test"
g=gestao(["gestor"],"gustavo.nogueira"); a=gestao(["apoio"],"silvia.moraes")
r=g.get(links(procurar(g,"cefor-c09r1p05"+E))[0]); u=re.search(r'<a href="([^"]*percurso[^"]*)"',r.html).group(1); x=g.get(u); print("percurso Gestor",x.status,x.texto()[:500]); print("percurso Apoio",a.get(u).status)
nova_rede(); correio("fora")
for k in range(16): Candidato(f"queda{k}@exemplo.test").pedir()
correio("normal"); print("falha geral:",re.findall(r"Os códigos de acesso podem.{0,330}",a.get(APOIO).texto()))
t=a.get(links(procurar(a,"queda3"))[0]).texto(); print(t[t.find("O que pode"):][:700])
