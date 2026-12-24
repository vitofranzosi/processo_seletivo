from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; ET="0c6ca48b-b0a0-54fb-8ca7-406971c9064d"
    p=s.gestao("treino.presidencia")
    p.goto(f"{E}/distribuicao/{ET}"); s.foto(p,"g06-distribuicao"); print(p.locator("main").inner_text()[:1800])
    for fo in p.locator("main form").all(): print("FORM",fo.get_attribute("action"),[ (b.inner_text()) for b in fo.locator("button").all()][:5],[(i.get_attribute("name"),i.get_attribute("type"),i.get_attribute("value")) for i in fo.locator("input:not([type=hidden]),select").all()][:14])
    a=s.gestao("treino.avaliacao1"); print("AVALIADOR",a.url); s.foto(a,"g07-entrada-avaliador"); print(a.locator("main").inner_text()[:1500])
ambos(f)
