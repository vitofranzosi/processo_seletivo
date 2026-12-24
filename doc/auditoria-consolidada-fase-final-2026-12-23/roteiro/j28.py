from drv import *
def f(s):
    if s.v=="antes": return
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; M=f"{E}/marcos/{I['marco']}"; L="?lista=162cb57b-a9bb-5ab8-8a77-4eccd233b550"
    p=s.gestao("treino.presidencia"); p.goto(M+"/corte"+L); t=p.locator("main").inner_text(); print("==CORTE",t[330:1500],[b.inner_text() for b in p.locator("main button:visible").all()])
    b=p.locator("main button:visible",has_text="Conferir antes de definir")
    if b.count():
        b.click(); p.wait_for_load_state(); s.foto(p,"g49-corte-vazio"); print([x.inner_text() for x in p.locator("main button:visible").all()]); p.locator("main button:visible").last.click(); p.wait_for_load_state(); print(p.locator("main").inner_text()[300:1000])
    g=s.gestao("paula.publica",["publicador"]); s.foto(g,"g50-atividades-publicador"); print("==PUB",g.locator("main").inner_text()[:1800]); g.goto(E+"/"); t=g.locator("main").inner_text(); i=t.find("O que fazer agora"); print(t[i:i+900])
    print([(a.inner_text()[:70],a.get_attribute("href")) for a in g.locator("main a").all() if "ublicar" in a.inner_text()])
if __name__=="__main__": ambos(f)
