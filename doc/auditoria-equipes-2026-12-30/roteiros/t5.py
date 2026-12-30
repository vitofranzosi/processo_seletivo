from nav import *
n=N(); g=n.entrar("Celso Viana"); c=dict(cliques=0,campos=0,pag=0); g.on("load",lambda _:c.__setitem__("pag",c["pag"]+1))
g.goto(B+"/gestao/acessos"); c.update(cliques=0,campos=0,pag=0)
g.get_by_role("link",name="Conceder acesso").click(); c["cliques"]+=1
g.locator("main input:not([type=hidden])").first.fill("Joana"); c["campos"]+=1
g.get_by_role("button",name="Buscar").click(); c["cliques"]+=1; g.wait_for_load_state(); n.foto("40-conceder-busca")
print(g.locator("main form").last.evaluate("f=>[...f.elements].map(e=>e.tagName+':'+e.name+':'+e.type)"))
g.locator("main select").last.select_option("integrante"); c["cliques"]+=1
g.get_by_role("button",name="Conferir").click(); c["cliques"]+=1; g.wait_for_load_state(); print("\n=== CONF",g.url,n.texto(900)); n.foto("41-conceder-confirmar")
m=g.locator("main textarea, main input[name=motivo]"); 
if m.count(): m.first.fill("Integra a comissão do PS-2026-011."); c["campos"]+=1
g.locator("main form button[type=submit]").last.click(); c["cliques"]+=1; g.wait_for_load_state(); print("\n=== FIM",g.url,g.locator("p.sucesso").all_inner_texts(),c)
for q,f in [("Marta Azevedo","42-minhas-marta-com-vinculo"),("André Paiva","43-minhas-andre-com-vinculo"),("Rui Tavares","44-minhas-rui")]:
    g=n.entrar(q); print("\n###",q,"pousa em",g.url); n.foto(f+"-pouso",full=False); g.goto(B+"/gestao/minhas-etapas"); print(n.texto(2000)); n.foto(f)
n.fim()
