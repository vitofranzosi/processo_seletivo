from conf import *
def h(s):
    r=s.inst("Renata"); r.goto(FORM); doc=r.locator("a",has_text="Visualizar").first.get_attribute("href"); ex=r.locator("button[formaction]").first.get_attribute("formaction")
    quem={"presidência":s.demo("treino.presidencia"),"Gestor":s.demo("aud.gestor",["gestor"]),"Auditor":s.demo("aud.auditor",["auditor"]),"Caio (papel, sem designação)":s.inst("Caio"),"Edu (exportador)":s.inst("Edu"),"Adriana (acessos)":s.inst("Adriana"),"membro da comissão":s.demo("treino.avaliacao1"),"Renata (designada)":r}
    D=ED.rstrip("/")
    for n,p in quem.items():
        def post(u,**f):
            p.goto(B+"/gestao/minhas-etapas"); tk=[c["value"] for c in p.context.cookies() if c["name"]=="csrftoken"]
            return p.request.post(B+u if u.startswith("/") else u, form={"csrfmiddlewaretoken":tk[0] if tk else "", **f}, headers={"Referer":B}).status
        g=lambda u:p.request.get(u).status
        print(f"{n:32} pagina {g(FORM)} doc {g(B+doc)} verificar {post(FORM+'/verificar',alcance='todos')} pessoa {post(ex)} definicao {g(D+'/formalizacao')} docs-convocacao {g(url('Alice'))} pagina-da-pessoa {g(url('Alice',''))} matriculas {g(D+'/matriculas')} acessos {g(B+'/gestao/acessos/formalizacao')}")
    a=s.novo(); print("anônimo", a.request.get(FORM).url, a.request.get(B+doc).url)
    p=quem["presidência"]; p.goto(FORM); print(txt(p)[:500]); foto(p,"43-presidencia-recusada")
rodar(h)
