from drv import *
from j16 import cartao
from j14 import docs, conferir
from j17 import desfechar
D=S/"docs"
def portal(s,n,vp="1366"):
    c=s.candidato(f"cefor-c09r1p0{n}@treinamento.exemplo.test",vp); u=[x.get_attribute("href") for x in c.locator("main a").all() if "acompanhamento" in (x.get_attribute("href") or "")][0]; c.goto(s.b+u.replace("acompanhamento","convocacao")); return c
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    a=portal(s,1); s.foto(a,"c08-aceita"); print("==ALICE",a.locator("main").inner_text()[:1500])
    b=portal(s,2)
    if s.v=="depois":
        for d in b.locator("main details").all(): pass
    b.locator("main input[type=file]").first.set_input_files(str(D/"diploma-bernardo-v2.pdf")); b.wait_for_timeout(200)
    (b.locator("main form button",has_text="Enviar") if s.v=="antes" else b.locator("main button",has_text=re.compile("^Enviar (o |1 )?documento"))).last.click(); b.wait_for_timeout(1200); s.foto(b,"c09-corrigido"); print("==BERN",b.locator("main").inner_text()[:500])
    c=portal(s,3); s.foto(c,"c10-cecilia-antes"); 
    if s.v=="depois":
        for d in c.locator("main details").all(): d.evaluate("e=>e.open=true")
        t=c.locator("main").inner_text(); i=t.find("Não vou ocupar"); print("==DESISTIR",t[i:i+900]); l=c.locator("main a,main button",has_text=re.compile("Desistir desta vaga")).first; print(l.get_attribute("href")); l.click(); c.wait_for_load_state(); s.foto(c,"c11-renuncia"); print(c.url,c.locator("main").inner_text()[:3000]); print([(i.get_attribute("name"),i.get_attribute("type")) for i in c.locator("main input,main textarea,main select").all()],[b.inner_text() for b in c.locator("main button").all()])
if __name__=="__main__": ambos(f)
