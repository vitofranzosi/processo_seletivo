"""Rascunho, cancelamento, troca de e-mail, e-mail novo que não chega, duas contas, duas unidades."""
from hom import *
correio("normal")
def t(rot,r): print(f"  {rot}: {r.status} {r.path} | {r.texto()[:200]}")
print("rascunho Tadeu"); a=Candidato("tadeu.gusmao@exemplo.test"); a.entrar()
i,req,b=inscrever(a,"SIM02",nome="Tadeu Gusmão Neves",semente=271828182); anexar(a,b,req[0]); t("remove",a.post(f"{b}/documentos/{req[0]}/remover"))
print("cancelamento Lúcia"); l=Candidato("lucia.taveira@exemplo.test"); l.entrar()
i,req,b=inscrever(l,"SIM02",nome="Lúcia Taveira Pinho",semente=161803398); anexar(l,b,req[0]); enviar(l,b)
r=l.get(b+"/cancelar"); print(re.findall(r'<(?:input|textarea|select)[^>]*name="([^"]+)"[^>]*',r.html))
r=l.post(b+"/cancelar",{"motivo":"","enviar":"1"}); t("pede",r)
r=l.post(b+"/cancelar/confirmar",{"codigo":"000000","ciente":"sim"}); t("código errado",r)
r=l.post(b+"/cancelar/confirmar",{"codigo":codigo(l.email),"ciente":"sim"}); t("certo",r)
print("troca de e-mail Nádia"); n=Candidato("nadia.quintela@exemplo.test"); 
import time
time.sleep(0)
n.entrar() if not sql("select 1 from identidade_desafiodeacesso where email_canonico='nadia.quintela@exemplo.test' and criado_em>now()-interval '60 s'") else None
