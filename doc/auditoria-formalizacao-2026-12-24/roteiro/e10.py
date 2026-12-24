from conf import *
def h(s):
    g=s.demo("aud.gestor",["gestor"]); g.goto(ED.rstrip("/")+"/atos/encerrar"); foto(g,"74-encerrar"); print("ENC",txt(g)[:2600]); print([b.inner_text() for b in g.locator("main button").all()])
    p=s.demo("treino.presidencia"); p.goto(ED.rstrip("/")+"/relatorio"); print("REL",txt(p)[:300]); print("formaliza" in p.content())
def j(s):
    a=s.inst("Adriana"); a.goto(B+"/gestao/acessos/formalizacao"); foto(a,"75-acessos-formalizacao"); print("ACESSOS",txt(a)[:1400]); a.goto(B+"/gestao/trilha-da-unidade"); foto(a,"76-trilha-unidade"); print("TRILHA",txt(a)[:900])
    a.goto(B+"/gestao/minhas-etapas"); print("ADRIANA",txt(a)[:700])
def c16(s):
    p=s.demo("treino.formalizacao",["formalizacao"]); p.goto(B+"/gestao/minhas-etapas"); print("C16",txt(p)[60:400]); p.goto(B+"/gestao/formalizacao/"); foto(p,"77-c16-lista"); print(txt(p)); p.locator("main ul a").first.click(); p.wait_for_load_state(); foto(p,"78-c16-edital"); print(txt(p)[:900])
if __name__=="__main__": rodar({"h":h,"j":j,"c":c16}[sys.argv[1]])
