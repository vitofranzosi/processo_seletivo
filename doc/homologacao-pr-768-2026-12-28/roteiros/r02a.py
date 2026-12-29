from hom import *
E=sql("select id from processos_edital where number='SIM02' and institution_scope='cefor'")[0][0]
i=Candidato("iara.fontes@exemplo.test"); i.entrar()
r=i.get("/selecoes/meus-dados"); print(r.status,re.findall(r'<(?:input|select)[^>]*name="([^"]+)"',r.html))
r=i.get(f"/selecoes/{E}/"); print(re.findall(r'(?:action|href)="([^"]*inscrev[^"]*)"',r.html)); print(r.texto()[:600])
