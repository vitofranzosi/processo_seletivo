from drv import *
from j16 import cartao
from j14 import docs, conferir
D=S/"docs"
def desfechar(p,s,E,I,nome,especie,fund,foto=None):
    p.goto(f"{E}/marcos/{I['marco']}/convocacao"); c=cartao(p,nome)
    for d in c.locator("details").all(): d.evaluate("e=>e.open=true")
    fo=c.locator("form[action$='/desfecho']").first
    fo.locator("select,[name=especie]").first.select_option(label=especie) if fo.locator("select").count() else None
    fo.locator("[name=fundamento]").fill(fund); fo.get_by_role("button",name="Registrar desfecho").click(); p.wait_for_load_state()
    if foto: s.foto(p,foto+"-conferencia")
    if p.locator("#conferir-o-texto").count():
        k=p.locator("#conferir-o-texto"); print("==CONFERE",k.inner_text()[:1500])
        for x in k.locator("input[type=checkbox]").all(): x.check()
        k.locator("button[value=confirmar]").click(); p.wait_for_load_state()
    if foto: s.foto(p,foto+"-pos")
    t=p.locator("main").inner_text(); i=t.find("(PPP)"); print("==POS",t[i:i+1500])
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia")
    desfechar(p,s,E,I,"Alice","Aceite","Documentação conferida e de acordo com o Edital.","g28-aceite")
if __name__=="__main__": ambos(f)
