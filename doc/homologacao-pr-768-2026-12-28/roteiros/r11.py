"""O registro de suporte quebrado de três jeitos, e o candidato praticando atos legítimos."""
from hom import *
import threading, time
correio("normal")
def ato(nome,f):
    t=time.time(); r=f(); print(f"   {nome:<34} HTTP {r.status} {time.time()-t:5.2f}s {r.path[-30:]} | {(re.findall(r'(?:Falta enviar|O arquivo tem|Inscrição enviada|Escolha um arquivo em PDF|Inscrição cancelada|falhou ao abrir|Protocolo INS-[0-9A-Z-]+)', r.texto()) or [''])[:2]}"); return r
def jornada(rot,k):
    print("\n==",rot); c=Candidato(f"falha{k}@exemplo.test")
    ato("pedir código",c.pedir); ato("entrar",lambda:c.digitar(codigo(c.email)))
    i,req,b=inscrever(c,"SIM02",nome=f"Falha Caso {k}",semente=500000000+k)
    ato("enviar sem documento (recusa)",lambda:enviar(c,b)); ato("anexar",lambda:anexar(c,b,req[0])); ato("anexar 11 MB (recusa)",lambda:anexar(c,b,req[0],pdf(11*1024*1024)))
    ato("enviar",lambda:enviar(c,b)); ato("pedir cancelamento",lambda:c.post(b+"/cancelar",{"motivo":""})); ato("cancelar",lambda:c.post(b+"/cancelar/confirmar",{"codigo":codigo(c.email),"ciente":"sim"}))
    print("   status:",sql(f"select status from inscricoes_inscricao where id='{i}'")," mensagens:",[m["assunto"][:40] for m in caixa(c.email)], "trilha:",[x[0] for x in sql(f"select operation from auditoria_registroauditoria where aggregate_id='{i}' order by occurred_at")])
    print("   registros: tentativas",sql(f"select count(*) from {T[0]} where inscricao_id='{i}'"),"envios",sql(f"select count(*), string_agg(resultado,',') from {T[1]} where inscricao_id='{i}'"))
T=["apoio_tentativanaoconcluida","apoio_enviodemensagem"]; RT="processo_seletivo_runtime"
nova_rede()
O=list(T); T=[t+"_x" for t in T]
sql("; ".join(f"alter table {o} rename to {n}" for o,n in zip(O,T)))
try: jornada("tabelas ausentes",5)
finally: sql("; ".join(f"alter table {n} rename to {o}" for o,n in zip(O,T)))
