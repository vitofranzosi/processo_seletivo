from nav import *
n=N(); g=n.entrar("Marta Azevedo"); pid,eid=IDS["simples"]
c=dict(cliques=0,campos=0,pag=0); g.on("load",lambda _:c.__setitem__("pag",c["pag"]+1))
def cl(l): c["cliques"]+=1; l.click(); g.wait_for_load_state()
al=B+f"/gestao/processos/{pid}/alocacoes"
g.goto(al); print("CONF antes:",g.locator("#conferencia-titulo ~ article ul").all_inner_texts())
# substituir: alocar Lia, retirar as 4 pendentes, propor a Lia, confirmar
c.update(cliques=0,campos=0,pag=0)
g.locator("tbody tr").filter(has_text="Lia Moura").locator("input[type=checkbox]").first.check(); c["cliques"]+=1; cl(g.get_by_role("button",name="Salvar alocação"))
cl(g.locator("a[aria-label*='Prova objetiva']").first); dist=g.url
ret=g.locator("fieldset").filter(has_text="Retirar atribuições"); 
print("quais são concluídas na lista de retirar?", ret.inner_text()[:200])
pend=[r.locator("td").nth(1).inner_text() for r in g.locator("main table tbody tr").all() if "0 de 1" in r.inner_text()]
for p in pend: ret.locator("label").filter(has_text=p).click(); c["cliques"]+=1
cl(g.get_by_role("button",name="Retirar as selecionadas")); print("RETIRAR→",g.url[-40:],n.texto(500)); n.foto("54-retirar-confirmar")
b=g.locator("main form button[type=submit]"); print([x.inner_text() for x in b.all()][:6])
if "remover" in g.url or "onfirm" in n.texto(3000): cl(g.get_by_role("button",name=re.compile("Confirmar|Retirar")).last)
g.goto(dist); g.locator("fieldset").filter(has_text="Entre quem distribuir").locator("label").filter(has_text="Lia Moura").click(); c["cliques"]+=1
cl(g.get_by_role("button",name="Propor distribuição")); print("PROPOSTA",n.texto(500))
cl(g.get_by_role("button",name=re.compile("Confirmar")).first); print("FIM",c,g.locator("p.sucesso, [role=status]").all_inner_texts()[:2])
# remover fantasma, que confere
g.goto(B+f"/gestao/processos/{pid}/comissao"); lis=g.locator("ul.comissao > li").filter(has_text="André Paiva").filter(has_text="Prova objetiva"); print("cartões do fantasma",lis.count()); lis.first.locator("summary").click(); lis.first.get_by_role("button",name=re.compile("Remover")).click(); g.wait_for_load_state()
g.goto(al); print("CONF depois de remover o membro:",g.locator("#conferencia-titulo ~ article").all_inner_texts()); n.foto("55-conferencia-fantasma")
n.fim()
