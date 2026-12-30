# formalização, conferência e presidência, com presidente e gestora
from nav import *
n=N(); g=n.entrar("Marta Azevedo"); pid,eid=IDS["simples"]
g.goto(B+f"/gestao/editais/{eid}/formalizacao"); n.foto("60-formalizacao-presidencia"); print(n.texto(1800))
g.goto(B+f"/gestao/processos/{IDS['grande'][0]}/comissao"); g.locator("#q").fill("sandra"); g.get_by_role("button",name="Filtrar").click(); g.wait_for_load_state(); n.foto("61-comissao-filtrada",full=False)
g.goto(B+f"/gestao/editais/{IDS['grande'][1]}"); n.foto("62-centro-topo",full=False)
# conflito: quem elaborou/avaliou e julga? Julgadora na comissão
g=n.entrar("Helena Prado"); g.goto(B+f"/gestao/processos/{IDS['grande'][0]}/comissao")
g.locator("#lista").fill("joana.freire@exemplo.test\npaulo.nery@exemplo.test"); g.get_by_role("button",name="Conferir a lista").click(); g.wait_for_load_state(); print("\nJULGADORA NA COMISSÃO:",n.texto(900))
# trocar a presidência: rebaixar única presidente
g.goto(B+f"/gestao/processos/{IDS['grande'][0]}/comissao"); li=g.locator("ul.comissao > li").first; li.locator("summary").click(); li.locator("select").select_option("MEMBRO"); li.get_by_role("button",name=re.compile("Alterar")).click(); g.wait_for_load_state(); print("\nREBAIXAR:",g.locator(".erro").all_inner_texts()); n.foto("63-recusa-presidencia",full=False)
li=g.locator("ul.comissao > li").nth(1); li.locator("summary").click(); li.locator("select").select_option("PRESIDENTE"); li.get_by_role("button",name=re.compile("Alterar")).click(); g.wait_for_load_state(); print("PROMOVER:",g.locator("p.sucesso").all_inner_texts(), [x.inner_text()[:40] for x in g.locator("ul.comissao > li").filter(has_text="Presidente").all()[:3]])
n.fim()
