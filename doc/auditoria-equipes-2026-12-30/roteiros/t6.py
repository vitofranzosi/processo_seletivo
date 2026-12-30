from nav import *
n=N(); g=n.entrar("Helena Prado"); pid,eid=IDS["simples"]
import re
def centro(tag):
    g.goto(B+f"/gestao/editais/{eid}"); g.locator("#quem-faz-o-que > summary").click()
    t=g.locator("#quem-faz-o-que").inner_text(); i=t.find("◐ Avaliação"); print(f"[{tag}] QFQ:",t[:90].replace("\n"," "),"…",t[i:i+900])
    a=g.locator("main").inner_text(); j=a.find("O que fazer agora"); print(f"[{tag}] AGORA:",a[j:j+900])
centro("antes")
g.goto(B+f"/gestao/processos/{pid}/comissao"); 
li=g.locator("ul.comissao > li").filter(has_text="Rui Tavares"); li.locator("summary").click(); n.foto("50-gerir-membro",full=False); print("PAINEL:",li.inner_text())
li.get_by_role("button",name=re.compile("Remover")).click(); g.wait_for_load_state(); print("DEPOIS:",g.url,g.locator("p.sucesso").all_inner_texts(),g.locator("main .aviso").all_inner_texts()[:1]); n.foto("51-removido",full=False)
centro("depois")
g.goto(B+f"/gestao/processos/{pid}"); print("PROCESSO:",n.texto(1500)[300:1500])
g.goto(B+f"/gestao/processos/{pid}/alocacoes"); d=g.locator("a[aria-label*='Prova objetiva']").first; d.click(); g.wait_for_load_state(); t=g.locator("main").inner_text(); print("DISTRIB:",t[:1500]); k=t.find("órfãs"); print("ORFAS:",t[k-20:k+700]); n.foto("52-distribuicao-orfas")
g=n.entrar("Rui Tavares"); g.goto(B+"/gestao/minhas-etapas"); print("RUI:",n.texto(700))
n.fim()
