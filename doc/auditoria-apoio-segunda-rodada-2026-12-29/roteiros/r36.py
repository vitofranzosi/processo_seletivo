import re
s=open("r33.py").read().split("def desf(")[0]; exec(s)
def desf(n,p,especie,fund,**x):
    c,m,e,i,_=conv(n,p); u=f"/gestao/editais/{e}/marcos/{m}/convocacao/{c}"; r=g.get(u)
    f=[f for f in re.findall(r'<form.*?</form>',r.html,re.S) if "/desfecho" in f][0]; d=campos(f); d.pop("csrfmiddlewaretoken"); d.update(especie=especie,fundamento=fund,**x)
    r=g.post(u+"/desfecho",d)
    f=[f for f in re.findall(r'<form.*?</form>',r.html,re.S) if 'name="especie"' in f and "texto_conferido" in f]
    if not f: print("sem confirmação",r.texto()[300:900]); return
    d=campos(f[0]); d.pop("csrfmiddlewaretoken",None); d.update({a:"1" for a in re.findall(r'type="checkbox"[^>]*name="([^"]+)"',f[0])}); d["etapa"]="confirmar"; d.update({k:v for k,v in x.items()})
    r=g.post(u+"/desfecho",d); q=sql(f"select especie from convocacao_desfechodaconvocacao where convocacao_id='{c}'")
    print(n,p,especie,r.status,q, "" if q else re.findall(r'role="alert"[^>]*>(.{0,400})',re.sub(r"<(?!/?role)[^>]+>"," ",r.html),re.S)[:2] or r.texto()[250:900])
desf("SIM12","p02","INDEFERIMENTO","O diploma apresentado não corresponde à formação exigida no Edital (fictício).")
desf("SIM24","p02","NAO_ATENDIMENTO","Não compareceu nem entregou os documentos no prazo (fictício).",outros_canais="nao")
