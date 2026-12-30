from nav import *
import json
n=N(); g=None; c=dict(cl=0,ca=0,pag=0)
def k(l): c["cl"]+=1; l.click(); g.wait_for_load_state()
def zera(t=None):
    if t: print("==",t,c)
    c.update(cl=0,ca=0,pag=0)
def abre(quem):
    global g; g=n.entrar(quem); g.on("load",lambda _:c.__setitem__("pag",c["pag"]+1)); return g
pid,e1,e2=IDS["grande"]; abre("Helena Prado")
# Multi-curso: o que a tela de hoje diz dos quatro cursos
g.goto(B+f"/gestao/processos/{pid}/alocacoes"); t=n.texto(99999); print("cursos citados na alocação:",{x:t.count(x) for x in("Pedagogia","Letras","Matemática","Informática")}); print("opções de Perfil na conferência:",g.locator("select[name=perfil_id]").first.locator("option").all_inner_texts()); n.foto("70-quatro-cursos")
g.locator("a[aria-label*='Prova objetiva']").first.click(); g.wait_for_load_state(); t=n.texto(99999); print("cursos na Distribuição:",sum(t.count(x) for x in("Pedagogia","Letras","Matemática","Informática")),"filtros:",g.locator("main form label").all_inner_texts()[:8]); n.foto("71-distribuicao-quatro-cursos")
# 20 pessoas em 5 Etapas, na tela de hoje, no Processo simples não serve (3 Etapas): usa o de rascunho? não. No grande, 5 Etapas do Edital 20, com 20 marcadas
g.goto(B+f"/gestao/processos/{pid}/alocacoes"); zera()
for i in range(1,20): c["cl"]+=1; g.locator("tbody tr").nth(i).locator("input[type=checkbox]").nth(i%5).check()
k(g.get_by_role("button",name="Salvar alocação")); zera("marcar 19 em 5 Etapas e salvar")
# trocar a presidência
g.goto(B+f"/gestao/processos/{pid}/comissao"); zera()
li=lambda t:g.locator("ul.comissao > li").filter(has_text=t).first
k(li("Aline Couto").locator("summary")); c["cl"]+=1; li("Aline Couto").locator("select").select_option("PRESIDENTE"); k(li("Aline Couto").get_by_role("button",name=re.compile("Alterar")))
k(li("Marta Azevedo").locator("summary")); c["cl"]+=1; li("Marta Azevedo").locator("select").select_option("MEMBRO"); k(li("Marta Azevedo").get_by_role("button",name=re.compile("Alterar"))); zera("trocar a presidência"); print(g.locator("p.sucesso").all_inner_texts())
g.set_viewport_size({"width":375,"height":812}); g.goto(B+f"/gestao/processos/{pid}/comissao"); print("375:",n.medir()); n.foto("72-comissao-375",False)
n.fim()
