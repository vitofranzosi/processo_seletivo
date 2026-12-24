from drv import *
def f(s):
    if s.v=="antes": return
    p=s.gestao("treino.presidencia"); p.goto(s.b+"/gestao/minhas-etapas?mostrar=requerem")
    t=p.locator("main").inner_text(); i=t.find("Requerem sua ação"); L=[l for l in t[i:].split("\n")]; k=[n for n,l in enumerate([x for x in L if x.strip()=="● Agora"],1)]; 
    n=0
    for a,l in enumerate(L):
        if l.strip()=="● Agora": n+=1; print(n,L[a+1][:70])
if __name__=="__main__": ambos(f)
