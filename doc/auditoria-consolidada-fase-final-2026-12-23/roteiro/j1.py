from drv import *
def f(s):
    I=ids(s.v)["C09"]
    p=s.gestao("treino.presidencia")
    p.goto(f"{s.b}/gestao/editais/{I['edital']}/")
    p.locator("a",has_text=re.compile("Definir até onde se chama")).first.click(); p.wait_for_load_state()
    s.foto(p,"g02-corte"); print(p.url); print(p.locator("main").inner_text()[:3500])
    print([ (b.inner_text(),b.get_attribute("name"),b.get_attribute("value")) for b in p.locator("main button").all()])
ambos(f)
