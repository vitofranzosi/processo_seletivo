from drv import *
D=S/"docs"
def f(s):
    if s.v=="antes":
        for q,n in (("alice","01"),("bernardo","02")):
            c=s.candidato(f"cefor-c09r1p{n}@treinamento.exemplo.test"); c.get_by_role("link",name="Ver convocação").first.click(); c.wait_for_load_state()
            c.locator("main input[type=file]").first.set_input_files(str(D/f"residencia-{q}.pdf")); c.locator("main form button",has_text="Enviar").first.click(); c.wait_for_load_state()
            if q=="alice": s.foto(c,"c06-tudo-enviado")
            print(q,c.locator("main").inner_text()[60:420])
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"
    p=s.gestao("treino.presidencia"); s.foto(p,"g18-atividades-com-docs"); p.goto(E+"/"); s.foto(p,"g19-centro-com-docs"); t=p.locator("main").inner_text(); i=t.find("O que fazer agora"); print("CENTRO",t[i:i+900])
    p.goto(f"{E}/marcos/{I['marco']}/convocacao"); m=s.foto(p,"g20-convocacao-com-docs"); print(m); t=p.locator("main").inner_text(); i=t.find("Chamadas praticadas",1500); print(t[i:i+1500])
    h=[a.get_attribute("href") for a in p.locator("main a").all() if (a.get_attribute("href") or "").endswith("/documentos")]; print(h)
    al=p.locator("main a[href$='/documentos']").first
    # a chamada da Alice
    for u in h:
        p.goto(s.b+u) if u.startswith("/") else None
        if "Alice" in p.locator("main").inner_text(): break
    s.foto(p,"g21-documentos-alice"); print("==DOCS",p.url,p.locator("main").inner_text()[:2500]); print([(b.inner_text()) for b in p.locator("main button").all()],[(i.get_attribute("name"),i.get_attribute("type"),i.get_attribute("value")) for i in p.locator("main input:not([type=hidden]),main select,main textarea").all()])
ambos(f)
