from drv import *
def f(s):
    I=ids(s.v)["C09"]
    em="cefor-c09r1p01@treinamento.exemplo.test"; c=s.candidato(em); print("LISTA",c.url); s.foto(c,"c01-inscricoes"); print(c.locator("main").inner_text()[:1500])
    link=re.search(r"http://\S+/convocacao",[m for m in s.mails() if em in m["to"] and "Convoca" in m["subject"]][-1]["text"]).group(0)
    c.goto(link); s.foto(c,"c02-convocacao"); print("==CONV",c.locator("main").inner_text()[:3500])
    for fo in c.locator("main form").all(): print("FORM",fo.get_attribute("action"),[b.inner_text() for b in fo.locator("button").all()][:5],[(i.get_attribute("name"),i.get_attribute("type")) for i in fo.locator("input:not([type=hidden]),select,textarea").all()][:14])
    m=s.candidato(em,"390",link.replace(s.b,"")); s.foto(m,"c02m-convocacao-390"); print("MOBILE",s.foto(m,"c02m-convocacao-390"))
    m.goto(link.replace("/convocacao","/acompanhamento")); s.foto(m,"c03m-acompanhamento-390"); c.goto(m.url); s.foto(c,"c03-acompanhamento"); print("==ACOMP",c.locator("main").inner_text()[:2500])
ambos(f)
