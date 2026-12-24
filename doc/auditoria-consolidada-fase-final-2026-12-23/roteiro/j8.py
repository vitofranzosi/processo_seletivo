from drv import *
import datetime
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia")
    p.goto(f"{E}/marcos/{I['marco']}/convocacao")
    fo=p.locator("main form[action$=titulares]"); v=(datetime.datetime.now()+datetime.timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
    fo.locator("[name=vencimento]").fill(v); fo.locator("button").first.click(); p.wait_for_load_state()
    s.foto(p,"g15-conferencia-titulares"); print("==CONF",p.url,p.locator("main").inner_text()[:4200])
    for fo in p.locator("main form").all(): print("FORM",[b.inner_text() for b in fo.locator("button").all()][:5],[(i.get_attribute("name"),i.get_attribute("type"),i.get_attribute("value")) for i in fo.locator("input:not([type=hidden]),select,textarea").all()][:14])
ambos(f)
