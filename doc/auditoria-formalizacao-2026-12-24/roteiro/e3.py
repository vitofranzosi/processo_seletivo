from a8 import *
def h(s):
    p=s.demo('treino.presidencia'); p.goto(url("Alice","")); d=p.locator("details",has=p.locator("summary",has_text="Registrar desistência depois do aceite")).first; d.evaluate("d=>d.open=true")
    d.locator("textarea").first.fill("Por e-mail, em 24/12/2026: mudou de cidade."); d.locator("form button").last.click(); p.wait_for_timeout(600)
    p.locator("main input[type=checkbox]:visible").first.check(); p.get_by_role("button",name="Registrar a desistência").click(); p.wait_for_timeout(700); p.wait_for_load_state(); print(txt(p)[250:900])
    r=s.inst("Renata"); r.goto(B+"/gestao/minhas-etapas"); t=txt(r); print("ATIV",t[90:420]); r.goto(FORM); foto(r,"54-setor-depois-da-desistencia"); t=txt(r); print("ALICE no corpo?", "Alice" in t[:t.find("Histórico de exp")], "| aviso?", "desist" in t.lower(), "renún" in t.lower()); print([x.inner_text() for x in r.locator("article h3").all()])
    r.goto(FORM+"/../../"); print(len(mails()), [m["subject"] for m in mails()[-6:]], [m["to"] for m in mails()[-6:]])
    p.goto(ED+"?fase=conclusao"); t=txt(p); i=t.find("Disponibilizar ao setor"); print("CENTRO",t[i:i+900]); foto(p,"55-centro-conclusao-depois")
rodar(h)
