from drv import *
def f(s):
    J=ids(s.v); I=J["C12"]; E=f"{s.b}/gestao/editais/{I['edital']}"; M=f"{E}/marcos/{I['marco']}"
    P=s.gestao("treino.presidencia"); P.goto(M+"/convocacao"); docs=[a.get_attribute("href") for a in P.locator("main a[href$='/documentos']").all()][0]
    s.foto(P,"g70-convocacao-C12"); t=P.locator("main").inner_text(); i=t.find("Neste recorte, agora"); print(t[i:i+700])
    urls={"centro":E+"/","corte":M+"/corte","ocupacao":M+"/ocupacao","convocacao":M+"/convocacao","historico":M+"/convocacao/historico","docs":s.b+docs,"formalizacao":E+"/formalizacao","setor":f"{s.b}/gestao/formalizacao/editais/{I['edital']}","matriculas":E+"/matriculas","encerrar":E+"/atos/encerrar"}
    quem=[("treino.presidencia",[]),("treino.avaliacao1",[]),("treino.avaliacao2",[]),("ana.gestora",["gestor"]),("paula.publica",["publicador"]),("jorge.julga",["julgador"]),("aldo.audita",["auditor"]),("treino.formalizacao",["formalizacao"]),("eva.exporta",["exportador"])]
    print("PAPEL".ljust(22),*[k[:9].ljust(9) for k in urls])
    for n,pp in quem:
        g=s.gestao(n,pp); ent=g.url.split("/gestao")[1]; r=[]
        for k,u in urls.items(): r.append(str(g.context.request.get(u,max_redirects=0).status))
        print((n.split(".")[1]).ljust(12),ent.ljust(16),*[x.ljust(9) for x in r])
        if n=="treino.avaliacao2":
            s.foto(g,"g71-entrada-conferente"); print("CONFERENTE",g.locator("main").inner_text()[:700]); x=g.goto(s.b+docs); s.foto(g,"g72-docs-conferente")
        g.context.close()
    s.erros=[e for e in s.erros if "403" not in e and "404" not in e]
if __name__=="__main__": ambos(f)
