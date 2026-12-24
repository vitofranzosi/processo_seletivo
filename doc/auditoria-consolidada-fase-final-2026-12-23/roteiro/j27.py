from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; M=f"{E}/marcos/{I['marco']}"
    p=s.gestao("treino.presidencia"); p.goto(E+"/"); p.locator("main a",has_text=re.compile("^Classificar a lista")).first.click(); p.wait_for_load_state(); s.foto(p,"g46-ppp-vazia"); bs=[b.inner_text() for b in p.locator("main button:visible").all()]; print(p.url[-90:],bs)
    n=0
    while n<3 and p.locator("main button:visible",has_text=re.compile("^(Emitir|Classificar|Conferir antes|Confirmar|Declarar|Gravar)")).count():
        b=p.locator("main button:visible",has_text=re.compile("^(Emitir|Classificar|Conferir antes|Confirmar|Declarar|Gravar)")).last; print("CLICK",b.inner_text()); b.click(); p.wait_for_load_state(); n+=1
        t=p.locator("main").inner_text(); 
        if "emitid" in t[:1500].lower() or "Próximo nesta lista" in t: break
    print("==PPP",p.locator("main").inner_text()[:900])
    p.goto(M+"/ocupacao"); s.foto(p,"g47-ocupacao-ppp"); t=p.locator("main").inner_text(); i=t.rfind("Pessoas pretas"); print("==OCUP",t[i:i+1200]); print([b.inner_text() for b in p.locator("main button:visible").all()])
    b=p.locator("main button:visible",has_text=re.compile("^(Apurar|Definir quem ocupa)"))
    if b.count(): b.last.click(); p.wait_for_load_state(); s.foto(p,"g48-ppp-apurada"); t=p.locator("main").inner_text(); print("==POS",t[200:1100]); i=t.rfind("Pessoas pretas"); print(t[i:i+1200]); print([b.inner_text() for b in p.locator("main button").all()])
if __name__=="__main__": ambos(f)
