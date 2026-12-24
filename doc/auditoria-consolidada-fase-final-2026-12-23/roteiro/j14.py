from drv import *
def docs(p,s,E,I,nome):
    p.goto(f"{E}/marcos/{I['marco']}/convocacao")
    for u in list(dict.fromkeys(a.get_attribute("href") for a in p.locator("main a[href$='/documentos']").all())):
        p.goto(s.b+u)
        if nome in p.locator("main").inner_text()[:200]: return
def abrir(p,s,i):
    ab=p.locator("main a:visible",has_text=re.compile("^Abrir")).nth(i)
    if s.v=="antes":
        with p.context.expect_page() as np: ab.click()
        np.value.close()
    else: ab.click()
    p.wait_for_timeout(500)
def conferir(p,s,titulo,res,motivo=""):
    # um item: abre, marca, registra. devolve gestos
    fo=p.locator("main form",has=p.locator("input[name=resultado]")).filter(has=p.get_by_role("button",name="Registrar conferência"))
    alvo=None
    for x in fo.all():
        cart=x.locator("xpath=ancestor::*[self::section or self::article or self::li][1]").inner_text()
        if titulo in cart[:300]: alvo=x; cartao=x.locator("xpath=ancestor::*[self::section or self::article or self::li][1]"); break
    a=cartao.locator("a:visible",has_text=re.compile("^Abrir")).first
    if s.v=="antes":
        with p.context.expect_page() as np: a.click()
        np.value.close()
    else: a.click()
    p.wait_for_timeout(700)
    if motivo and titulo.startswith("Diploma"): s.foto(p,"g22-conferindo",cheia=False)
    alvo.locator(f"input[value={res}]").check(force=True)
    if motivo: alvo.locator("[name=motivo]").fill(motivo)
    y0=p.evaluate("scrollY"); alvo.get_by_role("button",name="Registrar conferência").click(); p.wait_for_timeout(900); p.wait_for_load_state()
    print(titulo,res,"rolagem antes/depois",y0,p.evaluate("scrollY"))
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia"); docs(p,s,E,I,"Alice")
    conferir(p,s,"Diploma","CONFORME"); conferir(p,s,"Comprovante","CONFORME"); s.foto(p,"g23-alice-conforme"); print(p.locator("main").inner_text()[:1700])
    docs(p,s,E,I,"Bernardo"); conferir(p,s,"Diploma","PENDENTE","O arquivo está ilegível: envie uma cópia nítida, frente e verso."); s.foto(p,"g24-bernardo-pendente"); print("==BERN",p.locator("main").inner_text()[:900])
    conferir(p,s,"Comprovante","CONFORME")
    b=s.candidato("cefor-c09r1p02@treinamento.exemplo.test"); b.get_by_role("link",name="Ver convocação").first.click(); b.wait_for_load_state(); s.foto(b,"c07-pendencia"); print("==PORTAL",b.locator("main").inner_text()[:2300])
if __name__=="__main__": ambos(f)
