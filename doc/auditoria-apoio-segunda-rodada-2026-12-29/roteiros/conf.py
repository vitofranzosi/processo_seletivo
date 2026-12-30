from hom import *
nova_rede()
def ins(m,n): return sql(f"select i.id,i.protocolo,i.edital_id from inscricoes_inscricao i join processos_edital e on e.id=i.edital_id where i.email='{m}' and e.number='{n}' and e.institution_scope='cefor'")[0]
E="@treinamento.exemplo.test"
print("a) recurso SIM23 p04, hoje:"); c=Candidato("cefor-c23r1p04"+E); c.entrar(); i,p,e=ins(c.email,"SIM23"); r=c.get(f"/selecoes/inscricoes/{i}/recorrer"); obj=re.findall(r'<option value="([a-z_]+:[0-9a-f-]{36})"',r.html); print(r.status,r.path[-30:],obj); t=r.texto(); print(t[:600])
r=c.post(f"/selecoes/inscricoes/{i}/recorrer",{"objeto":obj[0],"fundamentacao":"Fictício: peço nova verificação."}) if obj else None; print("  interpôs hoje:",r and (r.status,r.path,r.texto()[:260]))
t=c.get(f"/selecoes/{e}/").texto(); 
for m in re.finditer(r"[^.]{0,140}ecurso[^.]{0,160}",t): print("   público:",m.group(0)[:300])
print("g) Lúcia recomeça depois de cancelar:"); l=Candidato("lucia.taveira@exemplo.test"); l.entrar(); e=edital("SIM02"); r=l.get(f"/selecoes/{e}/"); rota=re.search(r'action="([^"]*/inscrever)"',r.html); r=l.post(rota.group(1)) if rota else r; print("  ",r.status,r.path,r.texto()[:160])
print("local C24-01:"); k=Candidato("cefor-c24r1p01"+E); k.entrar(); i,_,_=ins(k.email,"SIM24"); print(k.get(f"/selecoes/inscricoes/{i}/convocacao").texto()[:1100])
