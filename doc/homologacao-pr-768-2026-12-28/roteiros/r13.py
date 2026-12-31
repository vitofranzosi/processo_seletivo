"""Retenção: envelhece cópias de registros reais e roda a limpeza com o papel de runtime."""
from hom import *
sql("""
insert into identidade_desafiodeacesso (id,email_canonico,finalidade,codigo_hash,origem_hash,expira_em,consumido_em,tentativas_codigo,tentativas_cpf,criado_em,envio)
select gen_random_uuid(), e, f, 'segredo','origem', now()-d*interval '1 day'+interval '10 min', case when c then now()-d*interval '1 day' end, 0, 0, now()-d*interval '1 day','aceito' from (values
 ('ret.semconta29@x.test','ENTRAR',29,false),('ret.semconta31@x.test','ENTRAR',31,false),('beatriz.duas@exemplo.test','ENTRAR',31,false),('beatriz.duas@exemplo.test','ENTRAR',366,true),('ret.usou200@x.test','ENTRAR',200,true),('convidado@x.test','ACOMPANHAR',200,true)) v(e,f,d,c);
insert into apoio_enviodemensagem (id,tipo,endereco,pessoa,iniciado_em,resultado,detalhe_tecnico,identificador,correlacao)
select gen_random_uuid(),'CODIGO_DE_ACESSO',e,'',now()-d*interval '1 day','ACEITA','','','ret' from (values ('ret.semconta29@x.test',29),('ret.semconta31@x.test',31),('beatriz.duas@exemplo.test',31),('beatriz.duas@exemplo.test',366)) v(e,d);
insert into apoio_tentativanaoconcluida (id,ocorrida_em,ato,natureza,motivo,pessoa,endereco,detalhe,correlacao,referencia)
select gen_random_uuid(),now()-d*interval '1 day',a,'recusa','x',p,e,'{}','ret','' from (values (29,'PEDIR_CODIGO','','ret.semconta29@x.test'),(31,'PEDIR_CODIGO','','ret.semconta31@x.test'),(31,'PEDIR_CODIGO','','beatriz.duas@exemplo.test'),(31,'PAGINA','',''),(366,'PAGINA','',''),(364,'RECORRER','cand:x',''),(366,'RECORRER','cand:x','')) v(d,a,p,e);
""")
