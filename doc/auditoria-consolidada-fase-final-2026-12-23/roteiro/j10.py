from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia"); p.goto(f"{E}/marcos/{I['marco']}/convocacao"); s.foto(p,"x01-falha-de-correio")
    if s.v=="depois": p.select_option("select[name=autoridade]",index=1)
    p.locator("main button",has_text=re.compile("(Emitir|Enviar) 3 ")).first.click(); p.wait_for_load_state()
    if "aviso" in p.url or p.locator("main h1").inner_text()!="Convocação": print("OUTRA",p.url,p.locator("main").inner_text()[:1500])
    s.foto(p,"g17-convocacao-comunicada"); t=p.locator("main").inner_text(); print(t[400:1900]); 
    for m in s.mails()[-3:]: print(m["subject"],m["to"])
    print(s.mails()[-1]["text"])
    c=s.candidato("cefor-c09r1p01@treinamento.exemplo.test"); print("LISTA",c.url); s.foto(c,"c01-inscricoes"); print(c.locator("main").inner_text()[:1200])
    print([(x.inner_text(),x.get_attribute("href")) for x in c.locator("main a").all()])
ambos(f)
