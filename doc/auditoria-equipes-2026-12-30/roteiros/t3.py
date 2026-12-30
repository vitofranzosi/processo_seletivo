# Processo grande: 42 membros, 2 Editais, 10 Etapas
from nav import *
n=N(); g=n.entrar("Helena Prado"); pid,e1,e2=IDS["grande"]
import time
for nome,u in [("20-comissao-42",f"/gestao/processos/{pid}/comissao"),("21-alocacoes-42",f"/gestao/processos/{pid}/alocacoes")]:
    t=time.time(); g.goto(B+u); print(nome,round(time.time()-t,2),"s",n.medir()); n.foto(nome); n.foto(nome+"-dobra",full=False)
# desenhar bancas: 8 pessoas por Etapa
g.goto(B+f"/gestao/processos/{pid}/alocacoes")
cols=g.locator("thead tr").nth(1).locator("th").count(); print("colunas",cols, g.locator(".etapa-nome").all_inner_texts())
clic=0
for col in range(cols):
    if col in (3,8): continue
    for i in range(6 if col%5!=1 else 3):
        linha=1+(col*4+i)%41
        g.locator("tbody tr").nth(linha).locator("input[type=checkbox]").nth(col).check(); clic+=1
print("marcações",clic); 
g.evaluate("scrollTo(0,1200)"); g.wait_for_timeout(200); n.foto("22-alocacoes-rolada",full=False)
g.get_by_role("button",name="Salvar alocação").click(); g.wait_for_load_state(); print(g.locator("p.sucesso").all_inner_texts(), g.locator("ul.resumo").inner_text().replace("\n"," "))
n.foto("23-alocacoes-preenchida")
# presidência para um novo cenário: busca na matriz apaga marcação não salva?
g.locator("tbody tr").nth(5).locator("input[type=checkbox]").nth(0).evaluate("e=>e.click()"); antes=g.locator("tbody input:checked").count()
g.locator("#q").fill("sandra"); g.get_by_role("button",name="Filtrar").click(); g.wait_for_load_state(); g.get_by_role("link",name="Limpar").click(); g.wait_for_load_state(); print("marcadas antes de filtrar",antes,"depois",g.locator("tbody input:checked").count())
for w in (375,768):
    g.set_viewport_size({"width":w,"height":812})
    for nome,u in [("comissao",f"/gestao/processos/{pid}/comissao"),("alocacoes",f"/gestao/processos/{pid}/alocacoes")]:
        g.goto(B+u); print(w,nome,n.medir()); n.foto(f"24-{nome}-{w}-dobra",full=False)
g.set_viewport_size({"width":1280,"height":800})
g.goto(B+f"/gestao/editais/{e1}"); g.locator("#quem-faz-o-que > summary").click(); print(g.locator("#quem-faz-o-que").inner_text()); g.locator("#quem-faz-o-que").screenshot(path=S+"/capturas/25-qfq-grande.png"); print("alturas centro",n.medir(), g.locator("#quem-faz-o-que").bounding_box())
n.fim()
