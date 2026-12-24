from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; ET="0c6ca48b-b0a0-54fb-8ca7-406971c9064d"
    a=s.gestao("treino.avaliacao1"); mesa=f"{s.b}/gestao/minhas-etapas/{I['edital']}/{ET}"
    a.goto(mesa+""); hs=[x.get_attribute("href") for x in a.locator("main table a").all()]
    print(a.locator("dialog").count())
    for n,h in enumerate(dict.fromkeys(hs)):
        a.goto(s.b+h)
        if n==0:
            s.foto(a,"g09-mesa"); print([(x.get_attribute("name"),x.get_attribute("type"),x.get_attribute("value")) for x in a.locator("main form input:not([type=hidden]),main form textarea,main form select").all()],[b.inner_text() for b in a.locator("main button").all()])
        r=a.locator("main input[type=radio]"); 
        lab=a.locator("main label",has_text=re.compile(r"^\s*(Deferid|Habilitad)")).first; lab.click()
        for t in a.locator("main form textarea").all():
            if t.is_visible() and not t.input_value(): t.fill("Documentação de acordo com o Edital.")
        a.get_by_role("button",name="Concluir avaliação",exact=True).click(); a.wait_for_timeout(400); a.wait_for_load_state()
        d=a.locator("dialog[open] button",has_text=re.compile("Concluir|Confirmar"))
        if d.count(): d.first.click(); a.wait_for_timeout(400)
        if a.locator("main button",has_text=re.compile("Concluir|Confirmar")).count() and n==0: print("DEPOIS CONCLUIR",a.url,a.locator("main").inner_text()[:600])
    p=s.gestao("treino.presidencia"); p.goto(f"{E}/distribuicao/{ET}?cobertura=completas")
    p.goto(f"{E}/distribuicao/{ET}")
    print(p.locator("main").inner_text()[:700]); print([b.inner_text() for b in p.locator("main button").all()])
    p.locator("main input[type=checkbox]:not([name=membro_id]):not([name=inscricao_id])").first.check(); print("==CONS"); p.get_by_role("button",name="Consolidar as selecionadas").click(); p.wait_for_load_state(); s.foto(p,"g10-consolidar"); print(p.url,p.locator("main").inner_text()[:1200],[b.inner_text() for b in p.locator("main button").all()])
ambos(f)
