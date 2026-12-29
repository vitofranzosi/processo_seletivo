"""Nádia: recusas, troca de arquivo, falha 500 de verdade, envio com o correio fora."""
from hom import *
import time
correio("normal")
def t(rot,r): print(f"  {rot}: {r.status} {r.path} | {r.texto()[:160]}")
n=Candidato("nadia.quintela@exemplo.test"); n.entrar()
i,req,base=inscrever(n,"SIM02",nome="Nádia Quintela Barros",semente=314159265); print(i,req)
def erro(r): return re.findall(r'(?:Falta enviar|Este arquivo|O arquivo|Escolha um|As duas decl)[^<]{0,140}', html.unescape(r.html))[:2]
print("sem doc", erro(enviar(n,base)))
print("jpeg", erro(anexar(n,base,req[0],b"\xff\xd8\xff\xe0"+b"0"*5000,"cpf-314.pdf")))
print("11MB", erro(anexar(n,base,req[0],pdf(11*1024*1024),"grande.pdf")))
print("sem arq", erro(n.post(f"{base}/documentos/{req[0]}")))
anexar(n,base,req[0],pdf(3000)); anexar(n,base,req[0],pdf(5200,b"b"),"rg2.pdf")
print("sem decl", erro(enviar(n,base,False)))
# falha 500 real: a trilha recusa a gravação do papel de runtime
sql("revoke insert on auditoria_registroauditoria from processo_seletivo_runtime")
r=enviar(n,base); print("500:", r.status, r.texto()); print(r.headers.get("X-Correlation-ID"))
sql("grant insert on auditoria_registroauditoria to processo_seletivo_runtime")
correio("fora"); r=enviar(n,base); t("enviou",r); print(r.texto()[:900]); correio("normal")
for l in sql(f"select to_char(ocorrida_em,'HH24:MI:SS.MS'),ato,natureza,motivo,detalhe,referencia,correlacao from apoio_tentativanaoconcluida where pessoa<>'' order by ocorrida_em"): print(l)
print(sql(f"select tipo,endereco,resultado,detalhe_tecnico from apoio_enviodemensagem where inscricao_id='{i}'"))
