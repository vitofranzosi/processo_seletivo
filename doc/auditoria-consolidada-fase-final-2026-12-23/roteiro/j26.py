from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; cv=f"{E}/marcos/{I['marco']}/convocacao"
    p=s.gestao("treino.presidencia"); p.goto(cv); b=p.locator("main form[action$='/vencidos'] button").first
    if b.count(): b.click(); p.wait_for_load_state(); s.foto(p,"g43-lote-nao-atendimento"); k=p.locator("#conferir-o-texto"); print("CONFERENCIA?",k.count()); 
    if p.locator("#conferir-o-texto").count():
        k=p.locator("#conferir-o-texto"); print(k.inner_text()[:1500]); k.locator("button[value=confirmar]").click(); p.wait_for_load_state()
    t=p.locator("main").inner_text(); i=t.find("(PPP)"); print("==POS",t[i:i+420])
    # formalização
    p.goto(f"{E}/formalizacao")
    for d in ("Diploma","Comprovante"): p.locator("main label",has_text=d).first.click()
    p.locator("main form",has=p.get_by_role("button",name="Gravar a definição")).locator("textarea,input[type=text]").first.fill("O setor precisa do diploma e do comprovante para o vínculo."); p.get_by_role("button",name="Gravar a definição").click(); p.wait_for_load_state(); print("==DEF",p.locator("main").inner_text()[:500])
    if s.v=="depois":
        fo=p.locator("main form",has=p.get_by_role("button",name=re.compile("^Designar para"))); 
        if fo.locator("select").count(): fo.locator("select").first.select_option(index=fo.locator("select option").count()-1)
        for r in fo.locator("input[type=radio]").all(): r.check()
        fo.locator("textarea,input[type=text]").last.fill("Setor de pessoas do Cefor."); fo.locator("button").click(); p.wait_for_load_state(); s.foto(p,"g44-designado"); print("==DES",p.locator("main").inner_text()[:500])
    p.goto(E+"/"); s.foto(p,"g45-centro-final"); t=p.locator("main").inner_text(); i=t.find("O que fazer agora"); print("==CENTRO",t[i:i+1500])
if __name__=="__main__": ambos(f)
