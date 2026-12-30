# A Distribuicao com quatro cursos: a lista, a proposta do rodizio (8 pessoas e so uma banca).
from nav import *
P=IDS["processo"]; E=IDS["edital"]; ET=IDS["etapas"]["Prova didática"]; D=f"/gestao/editais/{E}/distribuicao/{ET}"
n=N(1280,900); g=n.entrar("Marta Presidente"); r=g.goto(B+D); print("DIST",r.status,n.medir())
t=g.locator("main").inner_text(); print("na tela da Distribuicao:", {c:t.count(c) for c in ("Pedagogia","Letras","Matemática","Matematica","Informática","Informatica","Perfil","Curso")})
n.foto("01-distribuicao-inteira"); g.locator("#inscricoes").scroll_into_view_if_needed()
print("COLUNAS",[x.strip() for x in g.locator("table[data-selecionavel] thead th").all_inner_texts()]); print("FILTROS",[x.strip() for x in g.locator("form.filtros label").all_inner_texts()])
print("PAGINACAO", g.locator("main").inner_text().split("Quem avalia")[-1][-300:].replace("\n"," | "))
g.locator("section[aria-labelledby=inscricoes]").screenshot(path=S+"/capturas/02-distribuicao-lista-sem-curso.png")
for c in g.locator("input[id^=rodizio-]").all(): c.check()
g.get_by_role("button",name="Propor distribuição").click(); g.wait_for_load_state(); s=g.locator("section[aria-labelledby=rodizio]"); print("PROPOSTA:",s.inner_text()); s.screenshot(path=S+"/capturas/03-rodizio-proposta-oito.png")
g.goto(B+D)
for m in IDS["bancas"]["PED"]: g.locator(f"#rodizio-{m}").check()
g.get_by_role("button",name="Propor distribuição").click(); g.wait_for_load_state(); s=g.locator("section[aria-labelledby=rodizio]"); print("PROPOSTA SO PED:",s.inner_text()); s.screenshot(path=S+"/capturas/04-rodizio-proposta-banca-pedagogia.png")
r=g.goto(B+f"/gestao/editais/{E}/inscricoes"); print("INSCRICOES",r.status,n.medir()); n.foto("05-inscricoes-com-filtro-de-perfil"); print(n.texto(1500))
print([ (x.get_attribute("name"), x.locator("option").all_inner_texts()) for x in g.locator("main select").all()])
r=g.goto(B+f"/gestao/editais/{E}/distribuicao/{ET}/impedimentos"); print("IMPED",r.status); print(n.texto(900)); n.foto("06-impedimentos")
n.fim()
