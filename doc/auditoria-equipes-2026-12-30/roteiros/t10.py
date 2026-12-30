from nav import *
n=N(); g=n.entrar("Marta Azevedo"); pid,eid=IDS["simples"]; c=0
g.goto(B+f"/gestao/editais/{eid}/formalizacao"); g.locator("details.designar-em-separado summary").click(); n.foto("64-designar-formalizacao")
s=g.locator("details.designar-em-separado"); s.locator("select").first.select_option(label=re.compile("Rita").pattern and [o for o in s.locator("select option").all_inner_texts() if "Rita" in o][0]) if s.locator("select").count() else s.get_by_label(re.compile("Rita")).check()
s.locator("textarea,input[name*=motivo]").first.fill("Portaria de simulação."); s.get_by_role("button",name=re.compile("Designar")).click(); g.wait_for_load_state(); print("DESIGNAR:",g.locator("p.sucesso,.erro").all_inner_texts())
g=n.entrar("Rita Salgado"); print("menu Rita:",[x.strip() for x in g.locator(".shell nav a, aside a").all_inner_texts()][:12]); g.goto(B+"/gestao/minhas-etapas"); print(n.texto(500)); g.goto(B+"/gestao/formalizacao/"); print(n.texto(900)); n.foto("65-setor-lista")
g=n.entrar("Helena Prado"); g.goto(B+f"/gestao/processos/{IDS['grande'][0]}/alocacoes"); g.locator("tbody tr").nth(5).locator("input:checked").first.uncheck() if g.locator("tbody tr").nth(5).locator("input:checked").count() else None
n.fim()
