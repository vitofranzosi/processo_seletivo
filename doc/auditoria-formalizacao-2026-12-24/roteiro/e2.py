from a8 import *
def h(s):
    r=s.inst("Renata"); r.goto(B+"/gestao/minhas-etapas"); t=txt(r); print("ATIV",t[90:420]); foto(r,"50-setor-atividade-nova-chamada"); r.goto(FORM); foto(r,"51-setor-lista-com-nova-chamada"); print([x.inner_text() for x in r.locator("article h3, article > .nota").all()])
    p=s.demo('treino.presidencia'); p.goto(url("Alice","")); d=p.locator("details",has=p.locator("summary",has_text="Registrar desistência depois do aceite")).first; d.evaluate("d=>d.open=true"); foto(p,"52-desistencia-pos-aceite"); print(d.inner_text())
    f=d.locator("form").first; print([(i.get_attribute("name"),i.get_attribute("type")) for i in f.locator("input,textarea,select").all()])
    for c in f.locator("textarea:visible,input[type=text]:visible").all(): c.fill("Por e-mail, em 24/12/2026: mudou de cidade.")
    for c in f.locator("input[type=checkbox]:visible").all(): c.check()
    f.locator("button").last.click(); p.wait_for_timeout(700); p.wait_for_load_state(); foto(p,"53-desistencia-conferir"); print("->",p.url[-80:],txt(p)[:1800]); print([b.inner_text() for b in p.locator("main button").filter(visible=True).all()])
rodar(h)
