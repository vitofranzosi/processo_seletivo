from drv import *
# jornadas curtas do estado atual: C15 (vagas não preenchidas), C14, C11 (cota/autodeclaração), página pública com convocados
def f(s):
    J=ids(s.v); p=s.gestao("treino.presidencia")
    for c in ("C15","C07"):
        I=J[c]; E=f"{s.b}/gestao/editais/{I['edital']}"; p.goto(E+"/"); s.foto(p,f"g80-centro-{c}"); t=p.locator("main").inner_text(); i=t.find("Suas ações"); print(c,t[i:i+700].replace("\n\n"," / "))
    pub=s.novo(); I=J["C09"]; pub.goto(f"{s.b}/selecoes/{I['edital']}/"); s.foto(pub,"p01-pagina-publica"); t=pub.locator("main").inner_text(); 
    for k in ("onvoca","ncerrad"):
        for m in list(re.finditer(k,t))[:4]: print(k,"|",t[max(0,m.start()-70):m.start()+130].replace("\n"," "))
    l=[a.get_attribute("href") for a in pub.locator("main a").all() if "/convocacoes/" in (a.get_attribute("href") or "")]; print(l)
    if l: pub.goto(s.b+l[0]); s.foto(pub,"p02-relacao-convocados"); print(pub.locator("main").inner_text()[:1100])
if __name__=="__main__": ambos(f)
