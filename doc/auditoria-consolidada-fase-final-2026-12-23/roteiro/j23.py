from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia"); p.goto(f"{E}/formalizacao"); s.foto(p,"g37-formalizacao"); print("==FORM",p.locator("main").inner_text()[:2600]); print([b.inner_text() for b in p.locator("main button").all()])
    g=s.gestao("ana.gestora",["gestor"]); print("GESTOR",g.url); s.foto(g,"g38-entrada-gestor"); r=g.goto(f"{E}/matriculas"); print("MATR",r.status); s.foto(g,"g39-matriculas"); print(g.locator("main").inner_text()[:1500])
    g.goto(E+"/"); t=g.locator("main").inner_text(); i=t.find("O que fazer agora"); print("==GESTOR CENTRO",t[i:i+900]); s.foto(g,"g40-centro-gestor")
if __name__=="__main__": ambos(f)
