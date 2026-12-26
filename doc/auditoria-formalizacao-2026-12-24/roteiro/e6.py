from conf import *
def h(s):
    D=ED.rstrip("/")+"/formalizacao"; p=s.demo('treino.presidencia'); p.goto(D)
    li=p.locator(".designacoes-vigentes li",has_text="Renata"); li.locator("input[name=motivo]").fill("Renata entra em férias; Caio assume Logística."); li.get_by_role("button",name="Revogar").click(); p.wait_for_load_state(); t=txt(p); i=t.find("Quem acessa"); print(t[i:i+500]); foto(p,"56-revogada")
    p.locator("#pessoa-designada").select_option(label="Caio Secretaria"); p.get_by_label("Técnico em Logística — Vespertino").check(); p.fill("#motivo-designar","Substitui Renata nas férias."); p.get_by_role("button",name="Designar para o").click(); p.wait_for_load_state()
    r=s.inst("Renata"); r.goto(FORM); print("RENATA",r.url[-20:],txt(r)[:120]); r.goto(B+"/gestao/formalizacao/"); print(txt(r)[-200:]); foto(r,"57-renata-sem-designacao")
    k=s.inst("Caio"); k.goto(B+"/gestao/minhas-etapas"); print("CAIO ativ",txt(k)[90:360]); k.goto(FORM); foto(k,"58-caio-logistica"); t=txt(k); print(t[:500]); print(t[t.find("Histórico de exportações"):])
    b=P["Bernardo"]["insc"]; print("doc do outro curso:", k.request.get(FORM+f"/pessoas/{b}/documentos/apresentacao/{b}").status, "perfil alheio:", k.request.get(FORM+"?perfil="+b).status)
    c=s.novo(estado=str(S/"aud/st-bernardo.json")); c.goto(f"{B}/selecoes/inscricoes/{P['Bernardo']['insc']}/convocacao"); foto(c,"59-portal-aceito"); print("PORTAL",txt(c)[:1300])
rodar(h)
