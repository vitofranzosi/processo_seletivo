from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia")
    if s.v=="depois":
        p.goto(f"{E}/marcos/{I['marco']}/ocupacao")
        b=p.locator("main button",has_text="Definir quem ocupa")
        if b.count(): b.first.click(); p.wait_for_load_state(); s.foto(p,"g12-ocupacao-apurada"); print(p.locator("main").inner_text()[:900])
    p.goto(E+"/"); s.foto(p,"g13-centro-convocar")
    p.goto(f"{E}/marcos/{I['marco']}/convocacao"); s.foto(p,"g14-convocacao-antes-de-convocar"); print("==CONV",p.url,p.locator("main").inner_text()[:4500])
    for fo in p.locator("main form").all(): print("FORM",fo.get_attribute("action"),[b.inner_text() for b in fo.locator("button").all()][:5],[(i.get_attribute("name"),i.get_attribute("type"),i.get_attribute("value")) for i in fo.locator("input:not([type=hidden]),select,textarea").all()][:14])
ambos(f)
