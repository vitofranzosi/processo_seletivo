from drv import *
from j16 import cartao
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; cv=f"{E}/marcos/{I['marco']}/convocacao"
    p=s.gestao("treino.presidencia"); s.foto(p,"g41-atividades-vencida"); p.goto(cv); s.foto(p,"g42-convocacao-vencida"); t=p.locator("main").inner_text(); i=t.find("Neste recorte, agora"); print(t[i:i+650]); i=t.find("ACOMPANHAR"); print(t[i:i+1900]); 
    k=cartao(p,"Davi"); print("==CARTAO",k.inner_text()[:900]); print([(fo.get_attribute("action")[-40:],[b.inner_text() for b in fo.locator("button").all()]) for fo in p.locator("main form").all()])
if __name__=="__main__": ambos(f)
