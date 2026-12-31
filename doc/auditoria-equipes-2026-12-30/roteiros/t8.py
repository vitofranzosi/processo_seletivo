from nav import *
n=N(); g=n.entrar("Marta Azevedo"); pid,eid=IDS["simples"]
c=dict(cliques=0,campos=0,pag=0); g.on("load",lambda _:c.__setitem__("pag",c["pag"]+1))
def cl(l,espera=True): c["cliques"]+=1; l.click(); g.wait_for_load_state()
g.goto(B+f"/gestao/processos/{pid}/alocacoes"); g.locator("a[aria-label*='Prova objetiva']").first.click(); g.wait_for_load_state(); dist=g.url
t=g.locator("main").inner_text(); k=t.find("Distribuir o que falta"); print(t[k:k+2600])
print([ (b.inner_text(),b.get_attribute("name"),b.get_attribute("value")) for b in g.locator("main button").all()][:25])
# 1) "Devolva a alocação": readicionar Rui e realocar
g.goto(B+f"/gestao/processos/{pid}/comissao"); c.update(cliques=0,campos=0,pag=0)
g.locator("#identity_subject").fill("rui.tavares@exemplo.test"); c["campos"]+=1; cl(g.get_by_role("button",name="Continuar")); cl(g.get_by_role("button",name="Confirmar inclusão"))
cl(g.get_by_role("link",name="Alocação por Etapa").first); g.locator("tbody tr").filter(has_text="Rui Tavares").locator("input[type=checkbox]").first.check(); c["cliques"]+=1; cl(g.get_by_role("button",name="Salvar alocação")); print("\nREADICIONADO",c)
g.goto(dist); t=g.locator("main").inner_text(); k=t.find("Quem está alocado"); print(t[k:k+650]); n.foto("53-rui-readicionado-orfas")
n.fim()
