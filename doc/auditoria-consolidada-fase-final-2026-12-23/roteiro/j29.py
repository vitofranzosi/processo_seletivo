from drv import *
def f(s):
    if s.v=="antes": return
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; M=f"{E}/marcos/{I['marco']}"
    g=s.gestao("paula.publica",["publicador"]); g.goto(E+"/"); l=g.locator("main a",has_text=re.compile("^Publicar o resultado$"))
    if l.count():
        l.first.click(); g.wait_for_load_state(); s.foto(g,"g51-publicar-vazio"); print("==PUB",g.locator("main").inner_text()[:1200],[(x.get_attribute("name"),x.get_attribute("type")) for x in g.locator("main input:not([type=hidden]),main select").all()],[b.inner_text() for b in g.locator("main button").all()])
        for sel in g.locator("main select").all(): sel.select_option(index=1)
        g.locator("main button:visible",has_text=re.compile("Conferir|Publicar|Divulgar")).last.click(); g.wait_for_load_state(); print("==2",g.url[-40:],[b.inner_text() for b in g.locator("main button").all()],g.locator("main").inner_text()[:500])
        b=g.locator("main button:visible",has_text=re.compile("^(Publicar|Divulgar|Confirmar)"))
        if b.count(): b.last.click(); g.wait_for_load_state(); print("==3",g.locator("main").inner_text()[:600])
    p=s.gestao("treino.presidencia"); p.goto(M+"/ocupacao")
    for d in p.locator("main details").all(): d.evaluate("e=>e.open=true")
    t=p.locator("main").inner_text(); i=t.rfind("Pessoas pretas"); print("==OCUP",t[max(0,i-300):i+1600]); print([b.inner_text() for b in p.locator("main button:visible").all()])
if __name__=="__main__": ambos(f)
