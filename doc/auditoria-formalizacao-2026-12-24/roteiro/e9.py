from conf import *
def h(s):
    k=s.inst("Caio","375"); k.goto(FORM); print("375", foto(k,"70-setor-375")); k.goto(B+"/gestao/minhas-etapas"); foto(k,"71-atividades-375")
    p=s.demo("treino.presidencia"); p.goto(ED); print([ (a.inner_text(),a.get_attribute("href")) for a in p.locator("main a").all() if re.search("trilha|relat|ncerr|ormaliz",(a.inner_text()+str(a.get_attribute("href"))).lower())])
    p.goto(ED.rstrip("/")+"/relatorio"); t=txt(p); foto(p,"72-relatorio"); [print("REL",t[max(0,m.start()-200):m.start()+300].replace("\n"," ")) for m in list(re.finditer("ormaliza",t))[:4]]
    a=s.demo("aud.auditor",["auditor"]); a.goto(ED.rstrip("/")+"/formalizacao"); foto(a,"73-auditor-definicao"); 
    g=s.demo("aud.gestor",["gestor"]); g.goto(ED); print([ (a.inner_text(),a.get_attribute("href")) for a in g.locator("main a").all() if "ncerr" in a.inner_text().lower()])
rodar(h)
