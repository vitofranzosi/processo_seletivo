"""Reproduz os achados sobre os dados criados por r01 a r21. Só lê, salvo as entradas no portal."""
from hom import *
from playwright.sync_api import sync_playwright
from foto import contexto
E="@treinamento.exemplo.test"; nova_rede()
a=gestao(["apoio"],"silvia.moraes")
def pag(q,tipo="pessoas/"): l=[x for x in links(procurar(a,q)) if tipo in x]; return a.get(l[0]).texto() if l else ""
print("A1 convocada que já entregou tudo (SIM12)"); al="cefor-c12r1p01"+E; c=Candidato(al); c.entrar(); i=sql(f"select id from inscricoes_inscricao where email='{al}'")[0][0]
p=c.get(f"/selecoes/inscricoes/{i}/convocacao").texto(); print("  portal :",re.search(r"Seu próximo passo.{0,140}",p).group(0)); t=pag(al); print("  resumo :",re.search(r"Está convocada[^.]*\.",t).group(0)); print("  resposta:",re.search(r"Há uma convocação para você.{0,130}",t).group(0))
t=pag("cefor-c26r1p02"+E); print("  documento devolvido: no resumo?", "devolvido" in t.split("Consegue entrar")[0], "| na resposta sugerida?", "devolv" in t.split("Olá, Bernardo")[1].split("Copiar")[0])
print("A2 endereço sem conta"); 
for q in ("osvaldo.leite","queda3","trava1","vera.maciel"):
    t=pag(q,"enderecos/"); print(f"  {q:<14} caixa: «{t.split('O que pode ter acontecido')[1].split('Resposta sugerida')[0].strip()[:110]}» | manda olhar o spam:", "pasta de spam" in t)
print("A3 duas contas com o mesmo CPF"); print("  por nome:",len(links(procurar(a,"Tadeu"))),"| por CPF:",len(links(procurar(a,cpf(271828182)))),"| contas no banco:",sql(f"select count(*) from identidade_candidateidentity where cpf_normalizado='{cpf(271828182)}'")[0][0]); print("  pela conta nova:",re.search(r"Tem conta no portal[^.]*\.",pag("tadeu.outro@exemplo.test")).group(0))
print("A4 código para acrescentar e-mail"); print("  banco:",sql("select finalidade,envio from identidade_desafiodeacesso where email_canonico='nadia.nova@exemplo.tset'"),"| procura:",re.search(r"(Nada encontrado[^.]*)",procurar(a,"nadia.nova@exemplo.tset").texto()).group(1))
print("A5 mensagens cortadas"); r=a.get(links(procurar(a,"valentina.escala"))[0]); print("  banco:",sql("select count(*),count(*) filter (where resultado like 'FALHA%') from apoio_enviodemensagem where endereco='valentina.escala@exemplo.test'"),"| página:",r.html.count("quando-da-mensagem\""),"| resumo:",re.search(r"\d+ mensagens não saíram",r.texto()).group(0),"| avisa o corte:","Mostrando" in r.texto())
r=a.get(links(procurar(a,"valentina.escala"))[0]+"?todos=1"); print("  linha com 'ver todos':",r.html.count('class="passo'),"de mais de",int(sql("select count(*) from auditoria_registroauditoria where correlation_id='escala'")[0][0])+int(sql("select count(*) from apoio_tentativanaoconcluida where correlacao='escala'")[0][0]))
print("A6 procura"); print("  ",{q:len([l for l in links(procurar(a,q)) if tipo in l]) for q,tipo in (("Nádia Quintela","pessoas"),("Nadia Quintela","pessoas"),("Nádia Barros","pessoas"),("avaliacao2"+E.replace("exemplo","exemplo"),"equipe"))})
print("A7 código que não saiu, depois de vencido:",re.search(r"Para osvaldo[^.]*\.leite[^ ]* ?[^.]*\.",pag("osvaldo.leite","enderecos/")).group(0))
with sync_playwright() as pw:
    n=pw.chromium.launch(); x=n.new_context(viewport={"width":1280,"height":820}); x.add_cookies([{"name":k.name,"value":k.value,"url":BASE} for k in c.jar]); g=x.new_page(); g.goto(BASE+f"/selecoes/inscricoes/{i}/convocacao"); g.screenshot(path=str(S/"cap"/"30-portal-convocada-que-ja-entregou.png"))
    x,_=contexto(n,["apoio"],"silvia.moraes",1280,1150); g=x.new_page(); g.goto(BASE+links(procurar(a,al))[0]); g.locator(".resposta-sugerida summary").click(); g.screenshot(path=str(S/"cap"/"31-apoio-convocada-que-ja-entregou.png"))
    g.goto(BASE+links(procurar(a,"trava1"))[0]); g.locator(".resposta-sugerida summary").click(); g.screenshot(path=str(S/"cap"/"32-endereco-barrado-pela-rede.png"),clip={"x":0,"y":0,"width":1280,"height":780}); n.close()
