# Distribuicao manual da banca de Pedagogia, contando gestos: a unica lista por curso ao alcance da
# presidencia e a pagina do marco. Depois, uma inscricao de Informatica enviada a banca de Pedagogia.
from nav import *
P=IDS["processo"]; E=IDS["edital"]; ET=IDS["etapas"]["Prova didática"]; D=B+f"/gestao/editais/{E}/distribuicao/{ET}"
n=N(1280,900); g=n.entrar("Marta Presidente")
marcos=[]
g.goto(B+f"/gestao/editais/{E}")
for h in sorted({h for h in g.eval_on_selector_all("a[href]","x=>x.map(a=>a.getAttribute('href'))") if h and re.search(r"/marcos/[0-9a-f-]{36}$",h)}): marcos.append(h)
print("marcos no Centro:",len(marcos))
if not marcos:
    m=[l.split()[1] for l in open(S+"/mapa-marta.txt") if re.search(r"/marcos/[0-9a-f-]{36} ",l)]; marcos=[x.replace("/E/",f"/{E}/") for x in m]
lista={}
for h in marcos:
    g.goto(B+h); t=g.locator("main").inner_text(); c=re.search(r"Docente formador — (\w+)",t).group(1); lista[c]=sorted(set(re.findall(r"Treinamento (C9\d-\d\d)",t)))
    if c=="Pedagogia": n.foto("07-marco-unica-lista-por-curso-da-presidencia"); print(t[:900]); print("tem protocolo?", len(set(re.findall(r"\bIFES[\w-]+|\b[A-Z0-9]{4}-[A-Z0-9]{4}\b",t))))
print({k:len(v) for k,v in lista.items()}); json.dump(lista,open(S+"/lista.json","w"))
conta=dict(marcas=0,envios=0,paginas=0)
def nome(tr): m=re.search(r"C9\d-\d\d",tr.inner_text()); return m and m.group(0)
def mandar(curso,membros,limite=None,url=None,feitos=None):
    """Percorre as paginas marcando so as do curso."""
    pag=1; ja=0; feitos=feitos if feitos is not None else set()
    while True:
        g.goto(D+f"?pagina={pag}"); conta["paginas"]+=1; total=int(re.search(r"Página \d+ de (\d+)",g.locator("main").inner_text()).group(1))
        for i,mem in enumerate(membros):
            alvo=[tr for tr in g.locator("table[data-selecionavel] tbody tr").all() if nome(tr) in lista[curso] and nome(tr) not in feitos]
            alvo=alvo[::1][: (len(alvo)+1)//2] if i==0 and len(membros)==2 else alvo
            if not alvo: continue
            nomes=[nome(tr) for tr in alvo]
            for tr in alvo: tr.locator("input[type=checkbox]").first.check(); conta["marcas"]+=1
            g.locator(f"#membro-{mem}").check(); conta["marcas"]+=1
            if curso=="Pedagogia" and pag==1 and i==0: g.locator("section[aria-labelledby=inscricoes]").screenshot(path=S+"/capturas/08-marcando-pedagogia-a-olho.png")
            g.get_by_role("button",name="Distribuir as selecionadas").click(); g.wait_for_load_state(); conta["envios"]+=1; feitos.update(nomes)
            print("  ",curso,"p",pag,"->",g.locator("main .sucesso, main .erro").first.inner_text().replace("\n"," ")[:160])
            g.goto(D+f"?pagina={pag}")
        if pag>=total: break
        pag+=1
    return feitos
mandar("Pedagogia",IDS["bancas"]["PED"]); print("PEDAGOGIA:",conta)
# O erro que ninguem impede
g.goto(D+"?cobertura=sem_nenhum")
tr=next(t for t in g.locator("table[data-selecionavel] tbody tr").all() if nome(t) in lista["Informática"]); quem=nome(tr)
tr.locator("input[type=checkbox]").first.check(); g.locator(f"#membro-{IDS['bancas']['PED'][0]}").check(); g.get_by_role("button",name="Distribuir as selecionadas").click(); g.wait_for_load_state()
print("INFORMATICA PARA A BANCA DE PEDAGOGIA:",quem,g.locator("main .sucesso, main .erro").first.inner_text()); g.screenshot(path=S+"/capturas/09-encaminhada-a-banca-errada-sem-aviso.png")
json.dump({"errada":quem},open(S+"/errada.json","w"))
for c,b in (("Letras","LET"),("Matemática","MAT")): mandar(c,IDS["bancas"][b])
print("TRES CURSOS:",conta)
# o truque: com os outros tres cobertos, o rodizio so tem o quarto
g.goto(D)
for m in IDS["bancas"]["INF"]: g.locator(f"#rodizio-{m}").check()
g.get_by_role("button",name="Propor distribuição").click(); g.wait_for_load_state(); s=g.locator("section[aria-labelledby=rodizio]"); print("RODIZIO DO ULTIMO CURSO:",s.inner_text()); s.screenshot(path=S+"/capturas/10-rodizio-do-ultimo-curso.png")
g.get_by_role("button",name="Confirmar esta distribuição").click(); g.wait_for_load_state(); g.goto(D); n.foto("11-distribuicao-feita")
n.fim()
