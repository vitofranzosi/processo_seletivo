"""Reenvio pelo Gestor (com o correio fora, espera, aceito, repetido), e a trilha das consultas."""
from hom import *
import threading, time
nid=sql("select id from identidade_candidateidentity where nome like 'Nádia%'")[0][0]; iid=sql("select id from inscricoes_inscricao where email='nadia.quintela@exemplo.test'")[0][0]
g=gestao(["gestor"],"gustavo.nogueira"); u=f"{APOIO}pessoas/{nid}/inscricoes/{iid}/reenviar-confirmacao"
def recado(r): return re.findall(r'<p class="(?:sucesso|erro|aviso)" role="(?:status|alert)">([^<]+)',r.html)
correio("fora"); print("fora:",recado(g.post(u))); correio("normal"); print("logo depois:",recado(g.post(u)))
print("GET no endereço do reenvio:",g.get(u).status)
sql("update auditoria_registroauditoria set occurred_at=occurred_at where false")
time.sleep(61); antes=len(caixa("nadia.quintela@exemplo.test"))
rs=[]; h=[gestao(["gestor"],"gustavo.nogueira") for _ in range(3)]
ts=[threading.Thread(target=lambda n=n: rs.append(recado(n.post(u)))) for n in h]; [t.start() for t in ts]; [t.join() for t in ts]
print("três cliques simultâneos:",rs,"mensagens que saíram:",len(caixa("nadia.quintela@exemplo.test"))-antes)
print("de novo:",recado(g.post(u)), "botão ainda aparece?", "Reenviar a confirmação" in g.get(f"{APOIO}pessoas/{nid}").html)
print(sql(f"select actor_subject,operation,permission,new_state,reason,detalhe from auditoria_registroauditoria where aggregate_id='{iid}' and operation='CONFIRMAR_POR_EMAIL' order by occurred_at"))
print("consultas:",*sql("select actor_subject,aggregate_type,count(*),min(institution_scope) from auditoria_registroauditoria where operation='APOIO_CONSULTAR' group by 1,2 order by 1,2"),sep="\n  ")
print("vazou endereço?",sql("select count(*) from auditoria_registroauditoria where operation='APOIO_CONSULTAR' and (reason||coalesce(detalhe::text,'')||correlation_id) like '%@%'"))
a=gestao(["auditor"],"ana.auditora"); r=a.get("/gestao/trilha-da-unidade?assunto=apoio"); t=r.texto(); print(r.status,t[t.find("Quando"):][:900])
