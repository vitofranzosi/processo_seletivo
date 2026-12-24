from drv import *
def idd(v): return {l.split()[0]:dict(edital=l.split()[1],marco=l.split()[2]) for l in (S/f"idsd-{v}.txt").read_text().splitlines()}
def f(s):
    c=s.candidato("cefor-c09r1p05@treinamento.exemplo.test"); print("SUPLENTE",c.locator("main").inner_text()[60:350]); u=[x.get_attribute("href") for x in c.locator("main a").all() if "acompanhamento" in (x.get_attribute("href") or "")][0]; c.goto(s.b+u); s.foto(c,"c18-suplente-encerrado"); t=c.locator("main").inner_text(); i=t.find("Sua situação"); print("ACOMP",t[i:i+600])
    a=s.candidato("ana@exemplo.test"); s.foto(a,"c19-ana-lista"); print("ANA",a.url,a.locator("main").inner_text()[:500]); u=[x.get_attribute("href") for x in a.locator("main a").all() if "acompanhamento" in (x.get_attribute("href") or "")]
    if u:
        a.goto(s.b+u[0].replace("acompanhamento","convocacao")); s.foto(a,"c20-ana-convocacao"); print("==CONV",a.locator("main").inner_text()[:2200]); print([(x.inner_text()[:40],x.get_attribute("href")) for x in a.locator("main a").all()])
    I=idd(s.v)["E51"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    g=s.gestao("ana.gestora",["gestor"]); r=g.goto(E+"/matriculas"); s.foto(g,"g60-matriculas"); print("==MATR",r.status,g.locator("main").inner_text()[:1800],[b.inner_text() for b in g.locator("main button").all()])
    g.goto(f"{E}/marcos/{I['marco']}/convocacao"); s.foto(g,"g61-conv-51"); t=g.locator("main").inner_text(); i=t.find("Neste recorte, agora"); print("==CONVG",g.url[-60:],t[i:i+500]); i=t.find("Chamadas praticadas",1200); print(t[i:i+900])
if __name__=="__main__": ambos(f)
