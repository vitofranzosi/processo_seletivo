from drv import *
def cartao(p,nome): return p.locator("main [id^=chamada-]",has_text=nome).first.locator("xpath=ancestor-or-self::*[self::li or self::article or self::section][1]")
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia"); p.goto(f"{E}/marcos/{I['marco']}/convocacao")
    # aviso de pendência
    a=p.locator("main a,main button",has_text=re.compile("Avisar")).all(); print("AVISAR",[(x.evaluate("e=>e.tagName"),x.inner_text(),x.is_visible()) for x in a])
    for nome in ("Alice","Bernardo","Cecília"):
        c=cartao(p,nome); print(nome,c.get_attribute("id"))
        for d in c.locator("details").all(): d.evaluate("e=>e.open=true")
        if nome!="Bernardo":
            print(c.inner_text()[:2600]); print([(fo.get_attribute("action")[-40:],[b.inner_text() for b in fo.locator("button").all()],[(i.get_attribute("name"),i.get_attribute("type"),i.get_attribute("value")) for i in fo.locator("input:not([type=hidden]),select,textarea").all()],[o.inner_text() for o in fo.locator("option").all()]) for fo in c.locator("form").all()])
        else: c.screenshot(path=str(S/"cap"/f"g26-cartao-bernardo-{s.v}.png")); print("BERN",[b.inner_text() for b in c.locator("button,summary").all()])
if __name__=="__main__": ambos(f)
