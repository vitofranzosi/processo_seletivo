from drv import *
import datetime
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia"); p.goto(f"{E}/marcos/{I['marco']}/convocacao")
    fo=p.locator("main form[action$=titulares]")
    if fo.count():
        v=(datetime.datetime.now()+datetime.timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
        fo.locator("[name=vencimento]").fill(v); fo.locator("button").first.click(); p.wait_for_load_state()
        if s.v=="depois": p.select_option("select[name=autoridade]",index=1)
        p.locator("main button",has_text=re.compile("Convocar (as )?3")).last.click(); p.wait_for_load_state()
    s.foto(p,"g16-convocacao-praticada"); print("==POS",p.url,p.locator("main").inner_text()[:3800])
    em="cefor-c09r1p01@treinamento.exemplo.test"; print([ (m["subject"],m["to"]) for m in s.mails()][-4:])
    c=s.candidato(em); print("LISTA",c.url); s.foto(c,"c01-inscricoes"); print(c.locator("main").inner_text()[:1200])
    hs=[(x.inner_text(),x.get_attribute("href")) for x in c.locator("main a").all()]; print(hs)
ambos(f)
