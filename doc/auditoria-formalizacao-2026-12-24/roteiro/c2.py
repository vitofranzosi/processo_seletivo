from conf import *
def at(r, nome):
    r.goto(B+"/gestao/minhas-etapas"); foto(r, nome); t=txt(r); print("== ATIV", t[:t.find("Aqui estão os atos")][:900])
def h(s):
    n=len(mails()); D=ED.rstrip('/')+"/formalizacao"; p=s.demo('treino.presidencia'); p.goto(D)
    p.locator("#pessoa-designada").select_option(label="Renata Registro Acadêmico"); p.locator("#motivo-designar").fill("Memorando 12/2026: Renata atende as matrículas destes cursos."); p.get_by_role("button", name="Designar para o").click(); p.wait_for_load_state(); foto(p,"23-designada-sem-definicao"); i=txt(p).find("Quem acessa"); print(txt(p)[i:i+900])
    r=s.inst("Renata"); print("entrada:", r.url); at(r,"24-setor-designado-sem-definicao")
    r.goto(FORM); foto(r,"25-setor-edital-sem-definicao"); print(txt(r))
    p.goto(D)
    for nm in ("identificação","CPF","Histórico","residência","Certidão"): p.locator(".requisito-da-definicao", has_text=nm).locator("input").check()
    p.get_by_role("button", name="Gravar a definição").click(); p.wait_for_load_state(); print("SEM MOTIVO:", [x.inner_text() for x in p.locator("main .erro").all()], "marcados:", p.locator("input[name=requisito]:checked").count())
    p.fill("#motivo-da-definicao","Documentos que o Registro Acadêmico pede para matricular."); p.get_by_role("button", name="Gravar a definição").click(); p.wait_for_load_state(); foto(p,"26-definicao-gravada"); print(txt(p)[:900])
    at(r,"27-setor-atividades"); r.goto(FORM); print("FORM", foto(r,"28-setor-edital")); print(txt(r))
    r.goto(B+"/gestao/formalizacao/"); foto(r,"29-setor-lista"); print(txt(r)); print("mails novos", len(mails())-n)
rodar(h)
