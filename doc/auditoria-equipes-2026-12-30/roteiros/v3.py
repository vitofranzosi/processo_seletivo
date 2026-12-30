from nav import *
import nav
n=N(); g=None; c=dict(cl=0,ca=0,pag=0)
def k(l): c["cl"]+=1; l.click(); g.wait_for_load_state()
def abre(q):
    global g; g=n.entrar(q); g.on("load",lambda _:c.__setitem__("pag",c["pag"]+1)); return g
pid,eid=IDS["simples"]; cu=B+f"/gestao/processos/{pid}/comissao"
abre("Rui Tavares"); g.goto(B+"/gestao/minhas-etapas"); print("RUI em dois Processos:",n.texto(900).replace("\n"," ")[:520]); n.foto("80-rui-atividades")
abre("Marta Azevedo"); g.goto(cu); c.update(cl=0,ca=0,pag=0)
li=g.locator("ul.comissao > li").filter(has_text="Rui Tavares"); k(li.locator("summary")); k(li.get_by_role("button",name=re.compile("Remover"))); print("\nCONFERÊNCIA:",n.texto(1200)); n.foto("81-conferir-saida",False)
k(g.get_by_role("button",name="Remover da comissão")); print("REMOVIDO:",g.locator("p.sucesso").all_inner_texts())
g.goto(B+f"/gestao/editais/{eid}"); t=n.texto(9000); i=t.find("O que fazer agora"); print("\nCENTRO:",t[i:i+800]); n.foto("82-centro-redistribuir")
g.locator("#quem-faz-o-que > summary").click(); t=g.locator("#quem-faz-o-que").inner_text(); i=t.find("Avaliação"); print("QFQ:",t[i:i+520])
g.goto(B+"/gestao/minhas-etapas"); n.foto("83-marta-atividades"); l=g.get_by_role("link",name=re.compile("Redistribuir 4")); print("MINHAS ATIVIDADES:",l.all_inner_texts()); k(l); print("chegou:",g.url[-60:]); n.foto("84-avaliacoes-paradas",False); s=g.locator("section[aria-labelledby=avaliacoes-paradas]"); print("SEÇÃO:",s.inner_text())
k(s.get_by_role("button")); print("RETIRAR:",n.texto(420)); k(g.get_by_role("button",name=re.compile("Retirar 4")))
print("contadores:",[x.replace("\n"," ") for x in g.locator("nav[aria-label='Filtrar por cobertura'] a, [aria-label='Filtrar por cobertura'] li").all_inner_texts()][:5])
print("total até aqui",c)
g.goto(B+f"/gestao/processos/{pid}/alocacoes"); g.locator("tbody tr").filter(has_text="Lia Moura").locator("input").first.check(); g.get_by_role("button",name="Salvar alocação").click(); g.wait_for_load_state()
g.locator("a[aria-label*='Prova objetiva']").first.click(); g.wait_for_load_state(); g.locator("fieldset").filter(has_text="Entre quem distribuir").locator("label").filter(has_text="Lia").click(); g.get_by_role("button",name="Propor distribuição").click(); g.wait_for_load_state(); g.get_by_role("button",name=re.compile("Confirmar")).first.click(); g.wait_for_load_state(); print("DISTRIBUÍDO:",g.locator("[role=status]").all_inner_texts()[:1])
abre("Lia Moura"); g.goto(B+"/gestao/minhas-etapas"); print("LIA:",n.texto(400).replace("\n"," "))
# conferência do SIM12: quem sai deixa de ser listado
# sem seletor: recusa
nav.B="http://localhost:8292"; import nav as v; 
g=n.novo() or n.g; g.goto("http://localhost:8292/gestao/identificar"); g.get_by_role("link",name=re.compile("conta institucional")).click(); g.get_by_role("link",name="Helena Prado").click(); g.wait_for_load_state()
cu2=cu.replace("8291","8292"); g.goto(cu2); g.locator("#identity_subject").fill("André Paiva"); g.locator("#funcao").select_option("PRESIDENTE"); g.get_by_role("button",name="Continuar").click(); g.wait_for_load_state()
print("\nRECUSA:",g.locator(".erro").inner_text(),"| voltou com:",g.locator("#identity_subject").input_value(),g.locator("#funcao").input_value()); n.foto("85-recusa",False)
g.locator("#lista").fill("andre.paiva@exemplo.test\nninguem@exemplo.test"); g.get_by_role("button",name="Conferir a lista").click(); g.wait_for_load_state(); print("LISTA:",g.locator("section.consequencias").inner_text()); n.foto("86-lista",False)
n.fim()
