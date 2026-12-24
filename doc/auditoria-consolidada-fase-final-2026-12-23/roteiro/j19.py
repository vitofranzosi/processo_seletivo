from drv import *
from j16 import cartao
from j14 import docs, conferir
from j17 import desfechar
from j18 import portal
import datetime
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; em="cefor-c09r1p03@treinamento.exemplo.test"
    p=s.gestao("treino.presidencia")
    if s.v=="depois":
        c=portal(s,3); c.goto(c.url.rstrip("/")+"/renunciar"); n=len(s.mails()); c.get_by_role("button",name="Continuar e receber o código").click(); c.wait_for_load_state(); c.wait_for_timeout(600); s.foto(c,"c12-renuncia-codigo"); print("==COD",c.url,c.locator("main").inner_text()[:900]); m=s.mails()[-1]; print("MAIL",m["subject"],m["text"][:500])
        cod=re.search(r"\b(\d{6})\b",m["subject"]+" "+m["text"]).group(1); c.locator("main input[type=text],main input[name=codigo]").first.fill(cod)
        for x in c.locator("main input[type=checkbox]").all(): x.check()
        c.locator("main button",has_text=re.compile("Renunciar|Confirmar")).first.click(); c.wait_for_load_state(); s.foto(c,"c13-renunciou"); print("==FEITO",c.locator("main").inner_text()[:1100]); print("MAILS",[x["subject"] for x in s.mails()[n:]])
        s.foto(s.gestao("treino.presidencia"),"g29-atividades-renuncia")
        p.goto(E+"/"); t=p.locator("main").inner_text(); i=t.find("Suas ações"); print("==CENTRO",t[i:i+500])
        p.goto(f"{E}/marcos/{I['marco']}/convocacao"); k=cartao(p,"Cecília"); s.foto(p,"g30-convocacao-renuncia"); print("==CARTAO",k.inner_text()[:1300]); print([b.inner_text() for b in k.locator("button,summary,a").all()])
    else:
        desfechar(p,s,E,I,"Cecília","Desistência expressa","Desistiu por telefone em 23/12/2026.","g31-desistencia")
    docs(p,s,E,I,"Bernardo"); 
    conferir(p,s,"Diploma","CONFORME")
if __name__=="__main__": ambos(f)
