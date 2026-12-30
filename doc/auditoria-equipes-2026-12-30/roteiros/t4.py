# Outra ponta: quem recebeu atribuição; quem é fantasma; formalização; acessos
from nav import *
n=N()
def ver(nome,quem,u):
    g=n.entrar(quem); g.goto(B+u); print("\n#####",nome,quem,n.medir()); print(n.texto(1700)); n.foto(nome)
ver("30-minhas-andre","André Paiva","/gestao/minhas-etapas")
ver("31-minhas-lia","Lia Moura","/gestao/minhas-etapas")
ver("32-minhas-marta","Marta Azevedo","/gestao/minhas-etapas")
ver("33-minhas-rita","Rita Salgado","/gestao/minhas-etapas")
ver("34-acessos-celso","Celso Viana","/gestao/acessos")
ver("35-conceder-celso","Celso Viana","/gestao/acessos/conceder")
ver("36-designar-celso","Celso Viana","/gestao/acessos/formalizacao")
ver("37-comissao-celso","Celso Viana",f"/gestao/processos/{IDS['simples'][0]}/comissao")
ver("38-formalizacao-marta","Marta Azevedo",f"/gestao/editais/{IDS['simples'][1]}/formalizacao")
n.fim()
