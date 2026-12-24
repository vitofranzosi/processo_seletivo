from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; M=f"{E}/marcos/{I['marco']}"
    if s.v=="depois":
        p=s.gestao("treino.presidencia"); p.goto(M+"/ocupacao")
        for d in p.locator("main details").all(): d.evaluate("e=>e.open=true")
        b=p.locator("main button:visible",has_text="Definir quem ocupa cada vaga de novo")
        if b.count():
            fo=b.last.locator("xpath=ancestor::form"); fo.locator("textarea,input[type=text]").first.fill("O corte da lista foi emitido depois da apuração."); b.last.click(); p.wait_for_load_state()
        for d in p.locator("main details").all(): d.evaluate("e=>e.open=true")
        s.foto(p,"g52-declarar-nao-preenchida"); t=p.locator("main").inner_text(); i=t.rfind("Pessoas pretas"); print("==OCUP",t[200:600],"...",t[max(0,i-500):i+1500]); print([b.inner_text() for b in p.locator("main button:visible").all()])
        z=s.gestao("treino.formalizacao",["formalizacao"]); s.foto(z,"g53-setor-entrada"); print("==SETOR",z.url,z.locator("main").inner_text()[:900]); z.goto(s.b+"/gestao/formalizacao/"); print(z.locator("main").inner_text()[:700],[(a.inner_text()[:60],a.get_attribute("href")) for a in z.locator("main a").all()])
    g=s.gestao("ana.gestora",["gestor"]); print("GESTOR",g.url); s.foto(g,"g38-entrada-gestor"); g.goto(E+"/"); print([(a.inner_text()[:60],a.get_attribute("href")) for a in g.locator("main a").all() if re.search("ncerr",a.inner_text())])
    r=g.goto(E+"/atos/encerrar"); s.foto(g,"g54-encerrar"); print("==ENC",r.status,g.locator("main").inner_text()[:2500],[b.inner_text() for b in g.locator("main button").all()])
if __name__=="__main__": ambos(f)
