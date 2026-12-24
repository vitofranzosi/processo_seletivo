from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia")
    p.goto(f"{E}/marcos/{I['marco']}/corte")
    if s.v=="antes": p.get_by_role("button",name="Emitir corte").click()
    else:
        p.get_by_role("button",name="Conferir antes de definir").click(); p.wait_for_load_state(); s.foto(p,"g03-corte-conferencia"); print(p.locator("main").inner_text()[:2500])
        print([b.inner_text() for b in p.locator("main button").all()])
        p.locator("main button").last.click()
    p.wait_for_load_state(); s.foto(p,"g04-corte-emitido"); print("=====",p.url); print(p.locator("main").inner_text()[:2500])
    p.goto(E+"/"); s.foto(p,"g05-centro-apos-corte"); t=p.locator("main").inner_text(); i=t.find("O que fazer agora"); print("=====CENTRO"); print(t[i:i+1800])
    print([(a.inner_text(),a.get_attribute("href")) for a in p.locator("main a").all() if "distrib" in (a.get_attribute("href") or "") or "loca" in a.inner_text()][:6])
ambos(f)
