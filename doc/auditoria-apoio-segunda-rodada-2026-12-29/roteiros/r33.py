from hom import *
nova_rede(); g=gestao(["membro"],"treino.presidencia")
def conv(n,p): return sql(f"select c.id,c.marco_id,c.edital_id,i.id,i.email from convocacao_convocacao c join inscricoes_inscricao i on i.id=c.inscricao_id join processos_edital e on e.id=i.edital_id where e.number='{n}' and i.email like '%{p}@%' and e.institution_scope='cefor' order by c.criado_em desc")[0]
def campos(f): return {a:html.unescape(v) for a,v in re.findall(r'<input[^>]*name="([^"]+)"[^>]*?value="([^"]*)"',f)} | {a:html.unescape(t).strip() for a,t in re.findall(r'<textarea[^>]*name="([^"]+)"[^>]*>(.*?)</textarea>',f,re.S)}
def desf(n,p,especie,fund,**x):
    c,m,e,i,_=conv(n,p); u=f"/gestao/editais/{e}/marcos/{m}/convocacao/{c}"; r=g.get(u)
    for passo in range(2):
        fs=[f for f in re.findall(r'<form.*?</form>',r.html,re.S) if "/desfecho" in f]
        if not fs: break
        d=campos(fs[0]); d.pop("csrfmiddlewaretoken",None); d.update(especie=especie,fundamento=fund,**x)
        for a,v in re.findall(r'<button[^>]*name="([^"]+)" value="([^"]*)"',fs[0]):
            if passo: d[a]=v
        for a in re.findall(r'type="checkbox"[^>]*name="([^"]+)"',fs[0]): d[a]="on"
        r=g.post(u+"/desfecho",d)
    print(n,p,especie,r.status,sql(f"select especie from convocacao_desfechodaconvocacao where convocacao_id='{c}'"), "" if sql(f"select 1 from convocacao_desfechodaconvocacao where convocacao_id='{c}'") else r.texto()[:500])
desf("SIM12","p02","INDEFERIMENTO","O diploma apresentado não corresponde à formação exigida no Edital (fictício).")
# prazo vencido: o banco é descartável; adianta-se o vencimento com os gatilhos desligados nesta transação
for n,p in (("SIM24","p02"),("SIM26","p02")):
    c=conv(n,p); sql(f"begin; set local session_replication_role=replica; update convocacao_convocacao set vencimento=now()-interval '2 days' where id='{c[0]}'; commit")
    print("vencida",n,p,c[4])
desf("SIM24","p02","NAO_ATENDIMENTO","Não compareceu nem entregou os documentos no prazo (fictício).",outros_canais="nao")
# renúncia pelo portal
c=conv("SIM16","p03"); k=Candidato(c[4]); k.entrar(); b=f"/selecoes/inscricoes/{c[3]}/convocacao/renunciar"
r=k.get(b); print(r.status,r.texto()[:200]); f=[f for f in re.findall(r'<form.*?</form>',r.html,re.S) if "renunciar" in f]; print(f and campos(f[0]).keys())
r=k.post(b,campos(f[0])) if f else r; print(r.path,re.findall(r'<input[^>]*>',r.html)[1:6]); r=k.post(b+"/confirmar",{"codigo":codigo(c[4]),"ciente":"sim"}); print(r.status,r.path,r.texto()[:250])
