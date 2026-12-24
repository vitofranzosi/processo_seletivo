from drv import *
def cor(p,rx):
    for e in p.locator("main button:visible").all():
        if re.search(rx,e.inner_text()): return e.inner_text().strip()[:45], e.evaluate("e=>getComputedStyle(e).backgroundColor"), p.locator("h1").first.inner_text()[:50], [h.inner_text()[:40] for h in p.locator("main h2:visible").all()][:3]
def f(s):
    if s.v=="antes": return
    J=ids(s.v); p=s.gestao("treino.presidencia")
    u=lambda c:f"{s.b}/gestao/editais/{J[c]['edital']}/marcos/{J[c]['marco']}"
    p.goto(u("C10")+"/convocacao"); fo=p.locator("main form[action$=titulares]"); fo.locator("[name=vencimento]").fill("2027-01-10T18:00"); fo.locator("button").first.click(); p.wait_for_load_state(); print("convocar",cor(p,"^Convocar"))
    p.goto(u("C14")+"/corte"); b=p.locator("main button",has_text="Conferir antes"); 
    if b.count(): b.click(); p.wait_for_load_state(); print("corte",cor(p,"^Definir"))
    p.goto(u("C04")); b=p.locator("main button",has_text="Conferir antes"); 
    if b.count(): b.first.click(); p.wait_for_load_state(); print("classificar",cor(p,"^Classificar"))
    p.goto(u("C15")+"/ocupacao"); print("ocupar",cor(p,"^Definir quem"))
    g=s.gestao("ana.gestora",["gestor"]); g.goto(f"{s.b}/gestao/editais/{J['C14']['edital']}/atos/encerrar"); print("encerrar",cor(g,"^Confirmar"))
    g=s.gestao("paula.publica",["publicador"]); 
    # aceite: C09 encerrado; usa C11 (indeferimento de quem tem prazo) só até a conferência
    from j16 import cartao
    p.goto(u("C11")+"/convocacao"); k=cartao(p,"Cecília")
    for d in k.locator("details").all(): d.evaluate("e=>e.open=true")
    fo=k.locator("form[action$='/desfecho']").first; fo.locator("select").select_option(label="Indeferimento"); fo.locator("[name=fundamento]").fill("Teste de conferência, sem confirmar."); fo.locator("button").first.click(); p.wait_for_load_state(); s.foto(p,"g95-indeferimento-conferencia"); k=p.locator("#conferir-o-texto"); print("indeferir",k.locator("button[value=confirmar]").inner_text(),k.locator("button[value=confirmar]").evaluate("e=>getComputedStyle(e).backgroundColor")); print(k.inner_text()[:700]); print("nome na seção?", "Cecília" in k.inner_text())
if __name__=="__main__": ambos(f)
