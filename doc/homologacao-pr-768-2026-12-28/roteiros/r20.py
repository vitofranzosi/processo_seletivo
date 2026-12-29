from hom import *
E="@treinamento.exemplo.test"; nova_rede()
g=gestao(["gestor"],"gustavo.nogueira"); a=gestao(["apoio"],"silvia.moraes")
def pag(n,q): r=procurar(n,q); l=[x for x in links(r) if "pessoas/" in x]; return n.get(l[0]) if l else r
t=pag(a,"cefor-c26r1p03"+E).texto(); print("15 convocação recusada:",re.findall(r"Aviso: convocação publicada.{0,260}",t)[:1]); print("   aviso no topo:", "provavelmente não recebe" in t)
av=sql("select a.id,a.edital_id from avisos_aviso a join avisos_destinatariodoaviso d on d.aviso_id=a.id where d.endereco='cefor-c26r1p03"+E+"' limit 1"); print(av)
print("8/período encerrado"); n=Candidato("nadia.nova@exemplo.test"); n.entrar(); e=edital("SIM03"); p=sql(f"select distinct profile_id from inscricoes_inscricao where edital_id='{e}'")[0][0]
r=n.post(f"/selecoes/{e}/vagas/{p}/inscrever"); print("  portal",r.status,r.texto()[:200]); t=pag(a,"nadia.nova").texto(); print("  linha:",t[t.find("Linha do tempo"):][:420])
print("14 encerrado (SIM09):"); c=pag(a,"cefor-c09r1p05"+E).texto(); print("  ",re.findall(r"[^.]*recurso[^.]*\.",c)[:3])
iid=sql("select id,edital_id from inscricoes_inscricao where email='cefor-c09r1p05"+E+"'")[0]
r=pag(g,"cefor-c09r1p05"+E); u=re.search(r'<a href="([^"]*percurso[^"]*)"',r.html).group(1); r=g.get(u); print("12/13 percurso pelo Gestor",r.status,r.texto()[:300]); print("   apoio no percurso:",a.get(u).status, "apoio vê classificação na página?", "lugar" in c)
print("17 requerimento em rascunho SIM26 p03/p04"); print(sql("select i.email,r.* from requerimentos_requerimentodematricula r join inscricoes_inscricao i on i.id=r.inscricao_id")[:3])
print("falha geral no envio:", re.findall(r"Os códigos de acesso podem[^.]*\.[^.]*\.",a.get(APOIO).texto()))
