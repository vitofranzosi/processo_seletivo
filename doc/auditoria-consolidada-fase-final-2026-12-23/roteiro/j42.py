from drv import *
from j32 import idd
def f(s):
    J=ids(s.v); out=[]
    P=s.gestao("treino.presidencia",vp="390"); s.foto(P,"m01-entrada")
    for c in ("C10","C12"):
        I=J[c]; E=f"{s.b}/gestao/editais/{I['edital']}"; M=f"{E}/marcos/{I['marco']}"
        for k,u in {"centro":E+"/","ocupacao":M+"/ocupacao","convocacao":M+"/convocacao"}.items():
            P.goto(u); m=s.foto(P,f"m02-{c}-{k}"); print(c,k,"altura",m["altura"],"rolagemH",m["rolagemH"],"botoes",m["botoes"])
    P.goto(M+"/convocacao"); P.goto(s.b+P.locator("main a[href$='/documentos']").first.get_attribute("href")); m=s.foto(P,"m03-docs"); print("docs",m["altura"],m["rolagemH"])
    for n in ("01","02","03","04","05"):
        a=s.candidato(f"cefor-c09r1p{n}@treinamento.exemplo.test","390"); u=[y.get_attribute("href") for y in a.locator("main a").all() if "acompanhamento" in (y.get_attribute("href") or "")][0]; m0=s.foto(a,f"m04-lista-{n}"); a.goto(s.b+u); m=s.foto(a,f"m05-acomp-{n}"); print("cand",n,m0["rolagemH"],m["altura"],m["rolagemH"])
        if n!="05": a.goto(s.b+u.replace("acompanhamento","convocacao")); m=s.foto(a,f"m06-conv-{n}"); print("  conv",m["altura"],m["rolagemH"])
if __name__=="__main__": ambos(f)
