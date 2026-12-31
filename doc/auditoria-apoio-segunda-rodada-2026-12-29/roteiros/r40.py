"""Marina: a mesma pessoa em seis Editais, cada um numa fase. Banco descartável: reatribui inscrições dos cenários."""
from hom import *
nova_rede(); correio("normal")
m=Candidato("marina.prado@exemplo.test"); m.entrar(); i,req,b=inscrever(m,"SIM02",nome="Marina Prado Ferraz",semente=445566778); 
s,n,c,cn,e=sql("select identity_subject,nome,cpf,cpf_normalizado,email from inscricoes_inscricao where email='marina.prado@exemplo.test'")[0]
for x in ("c05r1p04","c09r1p03","c12r1p03","c18r1p03","c24r1p01"):
    sql(f"begin; set local session_replication_role=replica; update inscricoes_inscricao set identity_subject='{s}',nome='{n}',cpf='{c}',cpf_normalizado='{cn}',email='{e}',telefone='(27) 99700-3344' where email='cefor-{x}@treinamento.exemplo.test'; commit")
print(sql("select count(*) from inscricoes_inscricao where email='marina.prado@exemplo.test'"))
