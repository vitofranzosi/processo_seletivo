from drv import *
D=S/"docs"
def f(s):
    J=ids(s.v); c=s.candidato("cefor-c11r1p03@treinamento.exemplo.test"); u=[q.get_attribute("href") for q in c.locator("main a").all() if "acompanhamento" in (q.get_attribute("href") or "")][0]; c.goto(s.b+u.replace("acompanhamento","convocacao")); fs=c.locator("main input[type=file]"); print("inputs",fs.count(),c.locator("main h1").inner_text())
    if fs.count()>=2:
        for i in (0,1): fs.nth(i).set_input_files(str(D/"diploma-estela.pdf"))
        c.wait_for_timeout(500); t=c.locator("main").inner_text(); print("REPETIDO:",[l for l in t.split("\n") if re.search("mesmo arquivo|igual|repetid",l)]); s.foto(c,"c30-repetido")
    p=s.gestao("treino.presidencia"); I=J["C09"]; p.goto(f"{s.b}/gestao/editais/{I['edital']}/marcos/{I['marco']}/convocacao/historico"); t=p.locator("main").inner_text(); print("UUID no histórico:",len(re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}",t)))
    z=s.gestao("zeca.setor",["formalizacao"]); z.goto(s.b+"/gestao/formalizacao/"); print("SETOR",z.locator("main").inner_text()[:260])
    x=s.gestao("lia.nada"); r=x.goto(s.b+"/gestao/formalizacao/"); print("SEM PAPEL",x.locator("main").inner_text()[:200])
    g=s.gestao("treino.presidencia"); g.goto(f"{s.b}/gestao/editais/{J['C12']['edital']}/"); 
if __name__=="__main__": ambos(f)
