from drv import *
def f(s):
    if s.v=="antes": return
    p=s.gestao("treino.presidencia")
    for d in p.locator("main details").all(): d.evaluate("e=>e.open=true")
    t=p.locator("main").inner_text(); i=t.find("Requerem sua ação"); j=t.find("Impedidas"); print([l for l in t[i:j].split("\n") if l and l not in("● Agora","—")][:110])
    a=[x.get_attribute("href") for x in p.locator("main a",has_text=re.compile("Mostrar mais|mostrar")).all()]; print(a)
if __name__=="__main__": ambos(f)
