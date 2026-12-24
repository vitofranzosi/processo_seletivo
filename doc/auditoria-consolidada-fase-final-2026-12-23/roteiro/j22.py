from drv import *
import datetime
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; cv=f"{E}/marcos/{I['marco']}/convocacao"
    p=s.gestao("treino.presidencia"); p.goto(cv)
    for d in p.locator("main details").all(): d.evaluate("e=>e.open=true")
    fo=p.locator("main form[action$='/convocar']",has=p.locator("select[name=inscricao]")).first
    fo.locator("select[name=inscricao]").select_option(index=0 if "Davi" in fo.locator("select[name=inscricao] option").first.inner_text() else 1)
    v=(datetime.datetime.now()+datetime.timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M"); fo.locator("[name=vencimento]").fill(v)
    print([b.inner_text() for b in fo.locator("button").all()]); fo.locator("button:visible").last.click(); p.wait_for_load_state(); s.foto(p,"g35-chamar-um"); t=p.locator("main").inner_text(); print(p.url[-50:],t[:2600])
    if s.v=="depois" and p.locator("select[name=autoridade]").count():
        p.select_option("select[name=autoridade]",index=1); 
        for x in p.locator("main input[type=checkbox]").all(): print("CHECK",x.get_attribute("name")); x.check()
        p.locator("main button",has_text=re.compile("^Convocar")).last.click(); p.wait_for_load_state(); s.foto(p,"g36-chamado"); t=p.locator("main").inner_text(); i=t.find("(PPP)"); print("==POS",t[i:i+800])
if __name__=="__main__": ambos(f)
