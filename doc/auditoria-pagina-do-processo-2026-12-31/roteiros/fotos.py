import json,sys,os
from playwright.sync_api import sync_playwright
D=os.path.dirname(os.path.abspath(__file__)); A=json.load(open(D+"/alvos.json"))
fase,porta=sys.argv[1],sys.argv[2]; tela=sys.argv[3]; so=sys.argv[4:]
C=[("1-acumula","novo-acumula","lia"),("5-sem-atencao","SIM-TREINAMENTO-002","carlos"),("1-campus-gestor","novo-campus","gil"),("2-cefor-gestor","novo-cefor","helena"),("3-elaborador","novo-cefor","ana"),
("4-revisao-gestor","revisao","helena"),("4-revisao-homologador","revisao","hugo"),("4-homologado-publicador","homologado","carlos"),("4-revisao-campus","revisao-campus","gil"),
("5-ativo-gestor","SIM-TREINAMENTO-002","helena"),("5-ativo-rico","PS-DEMO-2026","helena"),("5-ativo-publicador","PS-DEMO-2026","carlos"),
("6-quatro","PS-EAD-2026-2","helena"),("6-trinta-e-um","PS-UAB-2026","helena"),("6-quatro-elaborador","PS-EAD-2026-2","ana"),
("7-encerrado","PS-ENCERRADO-2025","helena"),("7-cancelado","PS-CANCELADO-2026","helena")]
M={}
with sync_playwright() as p:
    b=p.chromium.launch()
    for larg,suf in(((1366,""),) if tela=="d" else ((390,"-cel"),)):
        for nome,proc,quem in C:
            if so and not any(nome.startswith(x) for x in so): continue
            x=b.new_context(viewport={"width":larg,"height":768 if larg>500 else 844},locale="pt-BR",device_scale_factor=2 if larg<500 else 1.5)
            x.add_cookies([{"name":"sessionid","value":A["cookies"][quem],"url":f"http://localhost:{porta}"}])
            g=x.new_page(); r=g.goto(f"http://localhost:{porta}/gestao/processos/{A['ids'][proc]}/")
            m=g.evaluate("""()=>{const v=(s)=>{const e=document.querySelector(s);return e?Math.round(e.getBoundingClientRect().top):null};
              const main=document.querySelector('main'); const t=main?main.innerText:'';
              return {h:document.documentElement.scrollHeight,lado:document.documentElement.scrollWidth>document.documentElement.clientWidth,palavras:t.split(/\\s+/).filter(Boolean).length,editais:v('#editais-titulo'),agora:v('#acoes-processo'),fimAgora:(()=>{const e=document.querySelector('#acoes-processo');return e?e.closest('section').innerText.split(/\\s+/).filter(Boolean).length:null})()}}""")
            m["status"]=r.status; M[nome+suf]=m
            g.screenshot(path=f"{D}/fotos/{fase}-{nome}{suf}.png",full_page=True); 
            open(f"{D}/fotos/{fase}-{nome}{suf}.txt","w").write(g.locator("main").inner_text())
            open(f"{D}/fotos/{fase}-{nome}{suf}.html","w").write(g.content())
            x.close()
    b.close()
json.dump(M,open(f"{D}/medidas-{fase}-{tela}.json","w"),indent=1)
for k,v in M.items(): print(k,v)
