from drv import *
def f(s):
    I=ids(s.v)["C12"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    a=s.gestao("treino.avaliacao1"); r=a.goto(E+"/atos/encerrar"); s.foto(a,"g73-encerrar-sem-papel"); print(r.status,a.locator("main").inner_text()[:900],[b.inner_text() for b in a.locator("main button").all()])
if __name__=="__main__": ambos(f)
