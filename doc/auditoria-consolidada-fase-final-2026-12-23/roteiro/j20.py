from drv import *
from j16 import cartao
from j17 import desfechar
import datetime
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; cv=f"{E}/marcos/{I['marco']}/convocacao"
    p=s.gestao("treino.presidencia")
    if s.v=="depois":
        p.goto(cv); k=cartao(p,"Cecília"); b=k.locator("a,button",has_text="Registrar a renúncia").first; b.click(); p.wait_for_load_state(); s.foto(p,"g31-desistencia-conferencia"); print("==REG",p.url[-60:],(p.locator("#conferir-o-texto") if p.locator("#conferir-o-texto").count() else p.locator("main")).inner_text()[:1700])
        z=p.locator("#conferir-o-texto") if p.locator("#conferir-o-texto").count() else p.locator("main")
        for x in z.locator("input[type=checkbox]").all(): x.check()
        z.locator("button[value=confirmar]" if z.locator("button[value=confirmar]").count() else "button").first.click(); p.wait_for_load_state(); s.foto(p,"g31-desistencia-pos")
    desfechar(p,s,E,I,"Bernardo","Aceite","Documentação conferida e de acordo com o Edital.")
    s.foto(p,"g32-vaga-reaberta"); t=p.locator("main").inner_text(); i=t.find("Neste recorte, agora"); print("==REAB",t[i:i+500]); i=t.find("FILA, SUPL"); print(t[i:i+1400])
    p.goto(E+"/"); s.foto(p,"g33-centro-vaga-reaberta"); t=p.locator("main").inner_text(); i=t.find("Suas ações"); print("==CENTRO",t[i:i+700])
if __name__=="__main__": ambos(f)
