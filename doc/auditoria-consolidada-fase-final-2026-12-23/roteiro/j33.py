from drv import *
from j32 import idd
from j16 import cartao
def f(s):
    I=idd(s.v)["E51"]; E=f"{s.b}/gestao/editais/{I['edital']}"; cv=f"{E}/marcos/{I['marco']}/convocacao"
    g=s.gestao("ana.gestora",["gestor"]); g.goto(cv); b=g.locator("main button:visible",has_text=re.compile("^(Emitir|Enviar) (1|a) ")).first; print(b.inner_text())
    if g.locator("select[name=autoridade]:visible").count(): g.locator("select[name=autoridade]:visible").first.select_option(index=1)
    b.click(); g.wait_for_load_state(); k=cartao(g,"Ana Silva")
    for d in k.locator("details").all(): d.evaluate("e=>e.open=true")
    print("OPCOES",[o.inner_text() for o in k.locator("select[name=especie]").first.locator("option").all()]); fo=k.locator("form[action$='/desfecho']").first; fo.locator("select").select_option(label="Aceite"); fo.locator("[name=fundamento]").fill("Atendeu à convocação e enviou o Requerimento."); fo.locator("button").first.click(); g.wait_for_load_state(); g.locator("#conferir-o-texto button[value=confirmar]").click(); g.wait_for_load_state(); t=g.locator("main").inner_text(); i=t.find("Desfecho registrado"); print("POS",t[i:i+400])
    x=s.gestao("eva.exporta",["exportador"]); s.foto(x,"g62-entrada-exportador"); print("EXP",x.url,x.locator("main").inner_text()[:500]); r=x.goto(E+"/matriculas"); s.foto(x,"g60-matriculas"); print("==MATR",r.status,x.locator("main").inner_text()[:2500],[b.inner_text() for b in x.locator("main button").all()])
    a=s.candidato("ana@exemplo.test"); u=[y.get_attribute("href") for y in a.locator("main a").all() if "acompanhamento" in (y.get_attribute("href") or "")][0]; a.goto(s.b+u.replace("acompanhamento","convocacao")); s.foto(a,"c21-ana-aceita"); print("==ANA",a.locator("main").inner_text()[:1200])
if __name__=="__main__": ambos(f)
