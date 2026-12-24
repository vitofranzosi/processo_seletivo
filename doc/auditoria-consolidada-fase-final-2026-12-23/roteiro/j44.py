from drv import *
# ordem dos cartões x "Pessoa N de M"; alturas; passos; aviso após fim do prazo
def f(s):
    J=ids(s.v); p=s.gestao("treino.presidencia")
    for c in ("C09","C11","C12"):
        I=J[c]; cv=f"{s.b}/gestao/editais/{I['edital']}/marcos/{I['marco']}/convocacao"; p.goto(cv); m=s.foto(p,f"g90-{c}")
        nomes=[re.search(r"— (\w+)",x.inner_text()).group(1) for x in p.locator("main [id^=chamada-]").all()]
        r=[]
        for u in list(dict.fromkeys(a.get_attribute("href") for a in p.locator("main a[href$='/documentos']").all())):
            p.goto(s.b+u); t=p.locator("main").inner_text(); r.append((re.search(r"— (\w+) Trein",t).group(1),re.search(r"Pessoa (\d+ de \d+)",t).group(1) if re.search(r"Pessoa (\d+ de \d+)",t) else None))
        print(c,"altura",m["altura"],"cartoes",nomes,"docs",r)
if __name__=="__main__": ambos(f)
