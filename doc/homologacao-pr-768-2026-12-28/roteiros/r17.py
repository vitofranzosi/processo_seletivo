import sys, json
from foto import *
nid=lambda n: sql(f"select id from identidade_candidateidentity where nome like '{n}%' and exists(select 1 from inscricoes_inscricao i join processos_edital e on e.id=i.edital_id where i.identity_subject=subject and e.institution_scope='cefor') order by created_at limit 1")[0][0]
end=lambda e: sql(f"select id from identidade_desafiodeacesso where email_canonico='{e}' limit 1")[0][0]
P={"01-procura-vazia":(None,APOIO),"02-procura-muitos":("treinamento",APOIO),"03-procura-nada":("lucia taveira",APOIO),"04-pessoa-nadia":(None,APOIO+"pessoas/"+nid("Nádia")),
 "05-pessoa-escala":(None,APOIO+"pessoas/"+nid("Valentina Escala")),"06-pessoa-impedida":(None,APOIO+"pessoas/"+nid("Cecília Treinamento C26-03")),"07-endereco-dominio":(None,APOIO+"enderecos/"+end("olavo.pires@gmial.com")),
 "08-endereco-recusado":(None,APOIO+"enderecos/"+end("osvaldo.leite@exemplo.test")),"09-codigo":(None,APOIO+"codigos/F8UE-B75K"),"10-equipe":(None,APOIO+"equipe/treino.avaliacao1")}
larg=[int(x) for x in sys.argv[1].split(",")]
with sync_playwright() as pw:
    nav=pw.chromium.launch()
    for L in larg:
        c,_=contexto(nav,["gestor"],"gustavo.nogueira",L); pg=c.new_page(); erros=[]; pg.on("console",lambda m: erros.append(m.text) if m.type=="error" else None)
        for n,(q,u) in P.items():
            pg.goto(BASE+u)
            if q is not None or n.startswith("01"):
                pg.fill("#termo",q or "")
                with pg.expect_navigation(): pg.keyboard.press("Enter")
            m=pg.evaluate("""()=>{const y=s=>{const e=document.querySelector(s);return e?Math.round(e.getBoundingClientRect().top+scrollY):null};
              const w=s=>{const e=document.querySelector(s);return e?Math.round(e.getBoundingClientRect().width):null};
              return {rola:document.documentElement.scrollWidth>innerWidth,alt:document.documentElement.scrollHeight,main:w('main'),acesso:y('#titulo-acesso'),insc:y('#titulo-inscricoes'),msg:y('#titulo-mensagens'),linha:y('#titulo-linha')}}""")
            print(L,n,json.dumps(m)); pg.screenshot(path=str(S/"cap"/f"{n}-{L}.png"),full_page=(n!="05-pessoa-escala")); 
            if n=="05-pessoa-escala" and L in (375,1440): pg.screenshot(path=str(S/"cap"/f"{n}-{L}-inteira.png"),full_page=True)
        print("erros de console:",erros[:3]); c.close()
    nav.close()
