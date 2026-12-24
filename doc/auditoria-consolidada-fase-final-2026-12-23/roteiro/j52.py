from drv import *
D=S/"docs"
def f(s):
    if s.v=="antes": return
    J=ids(s.v); I=J["C10"]; cv=f"{s.b}/gestao/editais/{I['edital']}/marcos/{I['marco']}/convocacao"; p=s.gestao("treino.presidencia"); p.goto(cv); fo=p.locator("main form[action$=titulares]")
    if fo.count():
        fo.locator("[name=vencimento]").fill("2027-01-10T18:00"); fo.locator("button").first.click(); p.wait_for_load_state(); p.select_option("select[name=autoridade]",index=1); p.locator("main button",has_text=re.compile("^Convocar 3")).click(); p.wait_for_load_state(); print(p.locator("main").inner_text()[300:700])
    c=s.candidato("cefor-c10r1p01@treinamento.exemplo.test"); u=[q.get_attribute("href") for q in c.locator("main a").all() if "acompanhamento" in (q.get_attribute("href") or "")][0]; c.goto(s.b+u.replace("acompanhamento","convocacao")); fs=c.locator("main input[type=file]"); print(fs.count())
    for i in (0,1): fs.nth(i).set_input_files(str(D/"diploma-estela.pdf"))
    c.wait_for_timeout(600); t=c.locator("main").inner_text(); print("REPETIDO:",[l for l in t.split("\n") if re.search("mesmo arquivo|igual|repetid",l)]); s.foto(c,"c30-repetido")
if __name__=="__main__": ambos(f)
