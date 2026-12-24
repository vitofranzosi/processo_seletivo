from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; M=f"{E}/marcos/{I['marco']}"
    if s.v=="depois":
        z=s.gestao("treino.formalizacao",["formalizacao"]); z.goto(f"{s.b}/gestao/formalizacao/editais/{I['edital']}"); s.foto(z,"g55-setor-edital"); print("==SETOR",z.locator("main").inner_text()[:1500],[(b.inner_text()) for b in z.locator("main button,main a").all()])
        b=z.locator("main button:visible,main a:visible",has_text=re.compile("(Gerar|Baixar|Exportar)")).last
        try:
            with z.expect_download(timeout=5000) as d: b.click()
            d.value.save_as(str(S/"pacote.zip")); print("ZIP ok")
        except Exception as e: print("sem download",z.url,z.locator("main").inner_text()[:600])
        p=s.gestao("treino.presidencia"); p.goto(M+"/ocupacao"); fo=p.locator("main form",has=p.get_by_role("button",name="Declarar a vaga não preenchida"))
        for d in p.locator("main details").all(): d.evaluate("e=>e.open=true")
        print(p.locator("main button",has_text="Declarar a vaga").count(),[(x.get_attribute("name"),x.evaluate("e=>e.type")) for x in fo.locator("input:not([type=hidden]),textarea,select").all()])
        for x in fo.locator("textarea").all(): x.fill("Ninguém concorreu na lista PPP, e o Edital não declara reversão.")
        for x in fo.locator("input[type=checkbox]").all(): x.check()
        for x in fo.locator("select").all(): x.select_option(index=1)
        if fo.count(): fo.locator("button").last.click(); p.wait_for_load_state()
        elif p.locator("main a",has_text="Declarar a vaga").count(): p.locator("main a",has_text="Declarar a vaga").first.click(); p.wait_for_load_state()
        s.foto(p,"g56-declarada"); print("==DECL",p.url[-60:],p.locator("main").inner_text()[:700])
    g=s.gestao("ana.gestora",["gestor"]); g.goto(E+"/atos/encerrar"); g.locator("main textarea").first.fill("Certame concluído; as chamadas possíveis foram feitas."); g.locator("main button").last.click(); g.wait_for_load_state(); s.foto(g,"g57-encerrado"); print("==ENC",g.url[-60:],g.locator("main").inner_text()[:900])
    for n in (1,3,4):
        c=s.candidato(f"cefor-c09r1p0{n}@treinamento.exemplo.test"); s.foto(c,f"c16-lista-encerrado-{n}"); print("LISTA",n,c.locator("main").inner_text()[60:420]); u=[x.get_attribute("href") for x in c.locator("main a").all() if "acompanhamento" in (x.get_attribute("href") or "")][0]; c.goto(s.b+u); s.foto(c,f"c17-acomp-encerrado-{n}"); t=c.locator("main").inner_text(); i=t.find("Sua situação"); print("ACOMP",t[i:i+650])
if __name__=="__main__": ambos(f)
