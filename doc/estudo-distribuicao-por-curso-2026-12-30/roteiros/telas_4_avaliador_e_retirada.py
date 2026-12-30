# O que o avaliador ve: Minhas atividades, a Mesa e a inscricao. E a retirada, a trilha e a agenda.
from nav import *
P=IDS["processo"]; E=IDS["edital"]; ET=IDS["etapas"]["Prova didática"]; D=B+f"/gestao/editais/{E}/distribuicao/{ET}"
errada="INS-2026-2GD39AWA"
CUR=("Pedagogia","Letras","Matemática","Informática")
def acha(g): t=g.locator("main").inner_text(); return {c:t.count("formador — "+c) for c in CUR}
n=N(1280,900)
g=n.entrar("Ana Pedagogia"); g.goto(B+"/gestao/minhas-etapas"); print("MINHAS ATIVIDADES",acha(g)); print(n.texto(900)); n.foto("12-minhas-atividades-avaliador")
g.goto(B+f"/gestao/minhas-etapas/{E}/{ET}"); print("MESA",g.url,acha(g),[x.strip() for x in g.locator("main thead th").all_inner_texts()]); print(n.texto(1800)); n.foto("13-mesa-do-avaliador"); print("a de Informatica esta na Mesa?", errada in g.locator("main").inner_text())
g.locator("tr",has_text=errada).locator("a").first.click(); g.wait_for_load_state(); print("INSCRICAO NA MESA",acha(g)); n.foto("14-inscricao-na-mesa-mostra-o-perfil",False)
print("BOTOES na Mesa:",g.locator("main button").all_inner_texts()); print("impedimento/devolver na Mesa?", [w for w in ("impedi","devolver","recusar") if w in g.locator("main").inner_text().lower()])
g=n.entrar("Marta Presidente"); g.goto(D+"?avaliador="); 
pg=1
while True:
    g.goto(D+f"?pagina={pg}")
    if errada in g.locator("section[aria-labelledby=inscricoes]").inner_text(): break
    pg+=1
print(g.locator("main input[name=atribuicao_id]").count())
g.locator("section[aria-labelledby=inscricoes] tr",has_text=errada).screenshot(path=S+"/capturas/15-linha-errada-na-distribuicao.png")
print("linha:",g.locator("section[aria-labelledby=inscricoes] tr",has_text=errada).inner_text())
x=g.locator("label",has_text=errada).filter(has=g.locator("input[name=atribuicao_id]")); print("rotulos de retirada:",g.locator("label:has(input[name=atribuicao_id])").first.inner_text())
prot=re.search(r"\S+",g.locator("section[aria-labelledby=inscricoes] tr",has_text=errada).locator("label").first.inner_text()).group(0); print("protocolo",prot)
l=g.locator("label:has(input[name=atribuicao_id])",has_text=prot)
print(l.count()); (l.first if l.count() else g.locator("label:has(input[name=atribuicao_id])").first).locator("input").check()
g.get_by_role("button",name=re.compile("[Rr]etirar")).last.click(); g.wait_for_load_state(); print("RETIRADA",acha(g)); print(n.texto(700)); n.foto("16-conferir-retirada")
for nome,u in (("17-ocorrencia",f"/gestao/editais/{E}/distribuicao/{ET}/ocorrencia"),("18-alocacoes",f"/gestao/processos/{P}/alocacoes"),("19-trilha",f"/gestao/editais/{E}/distribuicao/{ET}/trilha")):
    g.goto(B+u); print(nome,acha(g),[x.strip() for x in g.locator("main thead th").all_inner_texts()]); n.foto(nome)
n.fim()
