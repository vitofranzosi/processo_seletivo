from drv import *
from j14 import docs
from j17 import desfechar
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; cv=f"{E}/marcos/{I['marco']}/convocacao"
    p=s.gestao("treino.presidencia"); docs(p,s,E,I,"Bernardo")
    fo=p.locator("main form",has=p.locator("input[name=resultado]")).first
    if "versão 2" in fo.inner_text():
        a=p.locator("main a:visible",has_text=re.compile("^Abrir")).nth(1)
        if s.v=="antes":
            with p.context.expect_page() as np: a.click()
            np.value.close()
        else: a.click()
        p.wait_for_timeout(900); fo.locator("input[value=CONFORME]").check(force=True); fo.get_by_role("button",name="Registrar conferência").click(); p.wait_for_timeout(900)
    desfechar(p,s,E,I,"Bernardo","Aceite","Documentação conferida e de acordo com o Edital.")
    p.goto(cv); s.foto(p,"g32-vaga-reaberta"); t=p.locator("main").inner_text(); i=t.find("Neste recorte, agora"); print("==REAB",t[i-200:i+500]); i=t.find("FILA, SUPL"); print(t[i:i+900])
    p.goto(E+"/"); s.foto(p,"g33-centro-vaga-reaberta"); t=p.locator("main").inner_text(); i=t.find("Suas ações"); print("==CENTRO",t[i:i+700])
if __name__=="__main__": ambos(f)
