# Verificação na tela com login institucional: as mesmas situações da auditoria, agora com a 248
from nav import *
import time
n=N(); pid,eid=IDS["simples"]; g=n.entrar("Helena Prado"); c=dict(cl=0,ca=0,pag=0); g.on("load",lambda _:c.__setitem__("pag",c["pag"]+1))
def k(l): c["cl"]+=1; l.click(); g.wait_for_load_state()
def zera(): c.update(cl=0,ca=0,pag=0)
g.goto(B+f"/gestao/processos/{pid}"); print("PROCESSO:",g.locator(".cc-agora").inner_text()[:220].replace("\n"," ")); n.foto("60-processo-pede-comissao",False)
g.goto(B+f"/gestao/editais/{eid}"); t=n.texto(9000); i=t.find("Alocar membros"); print("CENTRO:",t[i:i+330].replace("\n"," ")); n.foto("61-centro-leva-a-comissao")
cu=B+f"/gestao/processos/{pid}/comissao"; g.goto(cu)
g.locator("#identity_subject").fill("Marta Azevedo"); g.locator("#funcao").select_option("PRESIDENTE"); g.get_by_role("button",name="Continuar").click(); g.wait_for_load_state()
print("NOME DIGITADO, com seletor ligado:",n.texto(700).replace("\n"," ")[:420])
g.goto(cu); g.locator("#identity_subject").fill("marta.azevedo@exemplo.test"); g.locator("#funcao").select_option("PRESIDENTE"); g.get_by_role("button",name="Continuar").click(); g.get_by_role("button",name="Confirmar inclusão").click(); g.wait_for_load_state()
g.locator("#lista").fill("rui.tavares@exemplo.test\nlia.moura@exemplo.test"); g.get_by_role("button",name="Conferir a lista").click(); g.get_by_role("button",name=re.compile("Confirmar")).click(); g.wait_for_load_state()
print("LOTE:",g.locator("p.sucesso").all_inner_texts()); print("AVISO:",g.locator("div.aviso").inner_text().replace("\n"," ")); n.foto("62-comissao-sem-acesso")
g.goto(B+f"/gestao/processos/{pid}/alocacoes"); n.foto("63-matriz-sem-acesso",False); print("MATRIZ:",g.locator("tbody th").all_inner_texts())
n.fim()
