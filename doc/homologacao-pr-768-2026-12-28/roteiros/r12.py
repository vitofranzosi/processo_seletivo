"""O registro travado: um processo segura a tabela por 12 s, e a pessoa pratica atos."""
from hom import *
import time
def trava(tabela,seg): return subprocess.Popen(["psql","-h","localhost","ps_homolog_768","-X","-q","-c",f"begin; lock table {tabela} in access exclusive mode; select pg_sleep({seg}); commit;"],stdout=subprocess.DEVNULL)
def mede(n,f):
    t=time.time(); r=f(); print(f"  {n:<44} HTTP {r.status} {time.time()-t:5.1f}s"); return r
nova_rede(); c=Candidato("trava2@exemplo.test"); c.entrar(); i,req,b=inscrever(c,"SIM02",nome="Trava Um",semente=600000002)
p=trava("apoio_tentativanaoconcluida",12); time.sleep(1)
mede("tentativas travada: anexar (ato que dá certo)",lambda:anexar(c,b,req[0]))
mede("tentativas travada: anexar 11 MB (recusa)",lambda:anexar(c,b,req[0],pdf(11*1024*1024))); p.wait()
p=trava("apoio_enviodemensagem",12); time.sleep(1)
mede("envios travada: enviar a inscrição",lambda:enviar(c,b)); p.wait()
print(sql(f"select status from inscricoes_inscricao where id='{i}'"))
