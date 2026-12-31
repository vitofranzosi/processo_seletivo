# Montagem da equipe do processo simples, pela Gestora, contando cliques, campos e páginas
from nav import *
n=N(); g=n.entrar("Helena Prado"); pid,eid=IDS["simples"]
conta={"cliques":0,"campos":0,"paginas":0}
g.on("load",lambda _: conta.__setitem__("paginas",conta["paginas"]+1))
def cl(l): conta["cliques"]+=1; l.click(); g.wait_for_load_state()
def ca(l,v): conta["campos"]+=1; l.fill(v)
def marca(t): print(f"--- {t}: {conta}")
for nome,u in [("01-lista-gestora","/gestao/"),("02-processo-simples",f"/gestao/processos/{pid}"),("05-centro-simples",f"/gestao/editais/{eid}"),("06-minhas-atividades-gestora","/gestao/minhas-etapas"),("08-formalizacao-gestora",f"/gestao/editais/{eid}/formalizacao"),("10-alocacoes-rascunho",f"/gestao/processos/{IDS['rascunho'][0]}/alocacoes"),("07-acessos-negado","/gestao/acessos"),("03-comissao-vazia",f"/gestao/processos/{pid}/comissao"),("04-alocacoes-vazia",f"/gestao/processos/{pid}/alocacoes")]:
    g.goto(B+u); n.foto(nome)
g.goto(B+"/gestao/"); conta.update(cliques=0,campos=0,paginas=0)
cl(g.locator(f"a[href*='{pid}/comissao']").first)
# presidência pelo NOME, como quem usa pela primeira vez
ca(g.locator("#identity_subject"),"Marta Azevedo"); g.locator("#funcao").select_option("PRESIDENTE"); conta["cliques"]+=1
cl(g.get_by_role("button",name="Continuar")); print(n.texto(900)); n.foto("11-conferir-nome-nao-achado"); marca("pelo nome")
cl(g.get_by_role("link",name="Cancelar e voltar"))
print("volta com dados?", repr(g.locator("#identity_subject").input_value()))
ca(g.locator("#identity_subject"),"marta.azevedo@exemplo.test"); g.locator("#funcao").select_option("PRESIDENTE"); conta["cliques"]+=1
cl(g.get_by_role("button",name="Continuar")); n.foto("12-conferir-achado"); print(n.texto(500))
cl(g.get_by_role("button",name="Confirmar inclusão")); marca("presidência incluída")
# dois avaliadores em lote
ca(g.locator("#lista"),"rui.tavares@exemplo.test\nlia.moura@exemplo.test\nandre.paiva@exemplo.test\nAndré Paiva"); cl(g.get_by_role("button",name="Conferir a lista")); n.foto("13-conferir-lote"); print(n.texto(1200))
cl(g.get_by_role("button",name=re.compile("Confirmar"))); marca("lote incluído"); print(n.texto(400)); n.foto("14-comissao-montada")
cl(g.get_by_role("link",name="Alocação por Etapa").first); marca("abriu alocação")
for i in range(3): conta["cliques"]+=1; g.locator("tbody input[type=checkbox]").nth(i+3).check()
n.foto("15-alocacoes-3etapas"); cl(g.get_by_role("button",name="Salvar alocação")); marca("alocou"); print(n.texto(700))
s=g.locator("select[name=membro_id]").first; print("opcoes",s.locator("option").all_inner_texts()); s.select_option(index=2); conta["cliques"]+=1; cl(g.get_by_role("button",name="Alocar à conferência")); marca("conferência"); print(g.url, "SUCESSO?", g.locator("p.sucesso").all_inner_texts())
g.goto(B+f"/gestao/editais/{eid}"); n.foto("16-centro-com-equipe"); d=g.locator("#quem-faz-o-que"); print("QFQ posição:",d.bounding_box(), d.get_attribute("open")); g.locator("#quem-faz-o-que > summary").click(); print(d.inner_text()); d.screenshot(path=S+"/capturas/17-quem-faz-o-que.png")
n.fim()
