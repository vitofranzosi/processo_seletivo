from hom import *
nova_rede(); E="otavio.segundo@exemplo.test"; C="14142135651"
x=Candidato(E); x.entrar(); r=x.post("/selecoes/meus-dados",{"nome":"Otávio Serrano","cpf":C,"data_nascimento":"1994-05-17"}); print("conta criada:",r.path,sql(f"select count(*) from identidade_candidateidentity where cpf_normalizado='{C}'"))
a=gestao(["apoio"],"silvia.moraes")
print("Cefor, por CPF:",len(links(procurar(a,C))),"| por nome:",len(links(procurar(a,"otavio serrano"))),"| por e-mail da 1ª:",len(links(procurar(a,"otavio.serrano@exemplo.test"))))
l=links(procurar(a,E)); t=a.get(l[0]).texto(); print("Cefor, pela conta nova:",len(l),"| menciona outra conta:","outra conta" in t,"|",re.search(r"Em resumo.{0,200}",t).group(0))
