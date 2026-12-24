from drv import *
from j14 import docs, conferir
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia")
    if s.v=="depois":
        docs(p,s,E,I,"Alice")
        for t in ("Diploma","Comprovante"): conferir(p,s,t,"CONFORME")
        s.foto(p,"g23-alice-conforme"); print(p.locator("main").inner_text()[:1100])
        docs(p,s,E,I,"Bernardo"); conferir(p,s,"Comprovante","CONFORME"); 
        a=p.locator("main a:visible",has_text=re.compile("^Abrir")).first; a.click(); p.wait_for_timeout(1500); s.foto(p,"g22-conferindo",cheia=False); print("PAGES",len(p.context.pages))
        s.foto(p,"g24-bernardo-pendente")
    p.goto(f"{E}/marcos/{I['marco']}/convocacao"); s.foto(p,"g25-convocacao-com-pendencia"); t=p.locator("main").inner_text(); i=t.find("Neste recorte, agora"); print(t[i:i+700])
    b=s.candidato("cefor-c09r1p02@treinamento.exemplo.test"); b.get_by_role("link",name="Ver convocação").first.click(); b.wait_for_load_state(); s.foto(b,"c07-pendencia"); print("ANDAMENTO",b.locator("main").inner_text()[600:1100])
ambos(f)
