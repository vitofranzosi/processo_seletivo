from drv import *
from j16 import cartao
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; cv=f"{E}/marcos/{I['marco']}/convocacao"
    c=s.candidato("cefor-c09r1p04@treinamento.exemplo.test"); s.foto(c,"c14-lista-vencida"); print("LISTA",c.locator("main").inner_text()[:400]); u=[x.get_attribute("href") for x in c.locator("main a").all() if "acompanhamento" in (x.get_attribute("href") or "")][0]
    c.goto(s.b+u); print("ACOMP",c.locator("main").inner_text()[:700]); c.goto(s.b+u.replace("acompanhamento","convocacao")); s.foto(c,"c15-convocacao-vencida"); print("==PORTAL",c.locator("main").inner_text()[:1300])
    p=s.gestao("treino.presidencia"); p.goto(cv); s.foto(p,"g42-convocacao-vencida"); t=p.locator("main").inner_text(); i=t.find("ACOMPANHAR"); print(t[i:i+2200]); print("==CARTAO",cartao(p,"Davi").inner_text()[:700])
    for fo in p.locator("main form").all(): print((fo.get_attribute("action")[-40:],[b.inner_text() for b in fo.locator("button").all()]))
if __name__=="__main__": ambos(f)
