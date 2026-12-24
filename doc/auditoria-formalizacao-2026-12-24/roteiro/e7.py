from conf import *
def h(s):
    D=ED.rstrip("/")+"/formalizacao"; p=s.demo('treino.presidencia'); p.goto(B+"/gestao/minhas-etapas"); t=txt(p); i=t.find("Designar"); print("PRES causa:", t[i:i+230])
    p.goto(D); p.locator("#pessoa-designada").select_option(label="Bia Bolsas"); p.get_by_label("Técnico em Informática para Internet — Noturno").check(); p.fill("#motivo-designar","Atende Informática."); p.get_by_role("button",name="Designar para o").click(); p.wait_for_load_state()
    k=s.inst("Caio"); k.goto(B+"/gestao/minhas-etapas"); print("CAIO ativ",txt(k)[90:360]); foto(k,"60-caio-atividade-que-nao-e-dele"); k.goto(FORM); print([x.inner_text() for x in k.locator("article h3").all()])
    # definição muda depois da entrega
    p.goto(D); p.locator(".requisito-da-definicao",has_text="Autodeclaração").locator("input").check(); p.fill("#motivo-da-definicao","O Registro Acadêmico pediu a autodeclaração dos cotistas."); p.get_by_role("button",name="Gravar a definição").click(); p.wait_for_load_state()
    k.goto(FORM); a=k.locator("article",has_text="Isadora"); print("ISADORA",a.inner_text()); foto(k,"61-definicao-mudou"); k.goto(B+"/gestao/minhas-etapas"); print("CAIO depois da definição",txt(k)[90:360])
    b=s.inst("Bia"); b.goto(FORM); foto(b,"62-bia"); print([x.inner_text() for x in b.locator("article > .nota").all()])
rodar(h)
