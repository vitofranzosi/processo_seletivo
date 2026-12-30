# As demais telas: resultados, conclusoes, agenda em montagem, recurso do julgador; e a lista da gestora.
from nav import *
P=IDS["processo"]; E=IDS["edital"]; ET=IDS["etapas"]["Prova didática"]; R=json.load(open(S+"/recurso.json"))["recurso"]
CUR=("Pedagogia","Letras","Matemática","Informática")
def ver(nome,u,full=True):
    r=g.goto(B+u); t=g.locator("main").inner_text(); print(nome,r.status,{c:t.count("formador — "+c) for c in CUR},"Perfil" in t,[x.strip().split("\n")[0] for x in g.locator("main thead th").all_inner_texts()][:14]); n.foto(nome,full)
n=N(1280,900); g=n.entrar("Marta Presidente")
ver("20-resultados",f"/gestao/editais/{E}/distribuicao/{ET}/resultados"); ver("21-conclusoes",f"/gestao/editais/{E}/distribuicao/{ET}/conclusoes")
for h in sorted({h for h in g.eval_on_selector_all("a[href]","x=>x.map(a=>a.getAttribute('href'))") if "agenda" in h}): print("  link",h[:110])
ver("22-agenda-montar",f"/gestao/editais/{E}/agenda-da-etapa/{ET}/montar"); print(n.texto(500)); 
ver("23-distribuicao-com-agenda",f"/gestao/editais/{E}/distribuicao/{ET}"); print("FILTROS",g.locator("form.filtros label").all_inner_texts())
g=n.entrar("Joana Julgadora"); ver("24-recursos",f"/gestao/editais/{E}/recursos"); ver("25-recurso",f"/gestao/recursos/{R}"); print(n.texto(1800))
g=n.entrar("Helena Gestora"); ver("26-inscricoes-da-gestora",f"/gestao/editais/{E}/inscricoes"); print([(x.get_attribute("name"),x.locator("option").all_inner_texts()) for x in g.locator("main select").all()])
n.fim()
