"""Duas contas com o mesmo CPF; equipe; recurso encerrado; avisos despachados; limite da rede; busca na lista de inscrições."""
from hom import *
g=gestao(["gestor"],"gustavo.nogueira")
print("== duas contas:", sql(f"select nome,cpf_normalizado,(select count(*) from inscricoes_inscricao where identity_subject=subject) from identidade_candidateidentity where cpf_normalizado='{cpf(271828182)}'"))
for q in ["Tadeu",cpf(271828182),"tadeu.outro@exemplo.test","tadeu.gusmao@exemplo.test"]:
    r=procurar(g,q); print("  ",q if "@" in q or q=="Tadeu" else "CPF inteiro",len(links(r)), [g.get(l).texto()[-0:].split("Em resumo")[1][:120] for l in links(r) if "pessoas/" in l])
print("== código para acrescentar e-mail, recusado:",sql("select finalidade,envio,criado_em from identidade_desafiodeacesso where email_canonico='nadia.nova@exemplo.tset'"),"achados:",len(links(procurar(g,"nadia.nova@exemplo.tset"))))
print("== cancelamento noutra unidade: na página da Beatriz (Cefor)")
r=procurar(g,"beatriz.duas@exemplo.test"); t=g.get(links(r)[0]).texto(); print("   mensagens de código:",t.count("Código de acesso ")," pedidos na linha:",t.count("Pediu o código"))
print("== equipe"); 
for q in ["treino.pres","Avaliação 2","silvia.moraes","formaliz"]:
    r=procurar(g,q); l=[x for x in links(r) if "equipe" in x]; print("  ",q,l[:2]); 
    if l: print("     ",g.get(l[0]).texto()[:700])
e=edital("SIM02"); r=g.get(f"/gestao/editais/{e}/inscricoes?busca=nadia.quintela"); print("== lista por e-mail",r.status,"Nádia" in r.html, re.findall(r'name="([a-z]+)"',r.html)[:6])
print("== limite da rede:", re.sub(r"\s+"," ",g.get(links(procurar(g,"trava1"))[0]).texto())[:900])
