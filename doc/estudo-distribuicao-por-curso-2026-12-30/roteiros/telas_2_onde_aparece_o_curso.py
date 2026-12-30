# Que telas ao alcance da presidencia (sem papel algum alem do acesso) ligam um protocolo ao curso?
from nav import *
from urllib.parse import urlparse
P=IDS["processo"]; E=IDS["edital"]
import sys
quem=sys.argv[1]; n=N(1280,900); g=n.entrar(quem)
visto=set(); fila=["/gestao/",f"/gestao/processos/{P}",f"/gestao/editais/{E}","/gestao/minhas-etapas"]; 
while fila and len(visto)<400:
    u=fila.pop(0)
    if u in visto: continue
    visto.add(u)
    try: r=g.goto(B+u)
    except Exception as e: continue
    if not r or r.status!=200 or "text/html" not in r.headers.get("content-type",""): print("  ",r.status if r else "?",u.replace(E,"E").replace(P,"P")); continue
    t=g.locator("body").inner_text(); prot=len(set(re.findall(r"\b2026-?[A-Z0-9-]{4,}\b",t))); cur=[c for c in ("Docente formador — Pedagogia","Docente formador — Letras","Docente formador — Matemática","Docente formador — Informática") if c in t]
    print("OK ",u.replace(E,"E").replace(P,"P")[:120],"| cursos:",len(cur),"| nomes de inscritos:",len(set(re.findall(r"Treinamento C9\d-\d\d",t))))
    for h in g.eval_on_selector_all("a[href]","x=>x.map(a=>a.getAttribute('href'))"):
        p=urlparse(h or ""); 
        if p.path.startswith("/gestao") and not p.query and "sair" not in p.path and "documento" not in p.path and (E in p.path or P in p.path): ("percursos" in p.path and any("percursos" in v for v in visto)) or fila.append(p.path)
n.fim()
