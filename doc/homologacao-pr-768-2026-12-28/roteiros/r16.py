"""Escala: Valentina com 12 inscrições em Editais diversos, 80 mensagens fora da fila e ~420 registros."""
from hom import *
nova_rede()
v=Candidato("valentina.escala@exemplo.test"); v.entrar(); i,req,b=inscrever(v,"SIM02",nome="Valentina Escala Ribeiro de Albuquerque Montenegro",semente=707106781); anexar(v,b,req[0]); enviar(v,b)
s=sql("select subject from identidade_candidateidentity where nome like 'Valentina Escala%'")[0][0]
cols="profile_id,modality_id,status,revision,telefone,declaracoes_aceitas_em,submitted_at,created_at,edital_id,versao_aceita_id,versao_reconhecida_id,comprovante_em_pdfa,data_nascimento,residencia_codigo_ibge,residencia_especie,residencia_municipio,residencia_uf,grupo_id"
sql(f"""insert into inscricoes_inscricao (id,identity_subject,nome,cpf,cpf_normalizado,email,protocolo,{cols})
select gen_random_uuid(),'{s}','Valentina Escala Ribeiro de Albuquerque Montenegro','{cpf(707106781)}','{cpf(707106781)}','valentina.escala@exemplo.test','INS-2026-ESC'||lpad(row_number() over()::text,5,'A'),{cols}
from (select distinct on (e.number) i.* from inscricoes_inscricao i join processos_edital e on e.id=i.edital_id where e.institution_scope='cefor' and i.status='SUBMETIDA' and e.number in ('SIM03','SIM04','SIM05','SIM07','SIM08','SIM09','SIM10','SIM12','SIM14','SIM18','SIM26') order by e.number,i.id) i""")
sql(f"""insert into apoio_enviodemensagem (id,tipo,endereco,pessoa,inscricao_id,iniciado_em,resultado,detalhe_tecnico,identificador,correlacao)
select gen_random_uuid(),(array['CODIGO_DE_ACESSO','CONFIRMACAO_DA_INSCRICAO','CONVOCACAO','MUDANCA_NO_ACESSO'])[1+n%4],'valentina.escala@exemplo.test','{s}',null,now()-n*interval '9 hours',case when n%11=0 then 'FALHA_DEFINITIVA' when n%17=0 then 'INDETERMINADA' else 'ACEITA' end,case when n%11=0 then 'SMTPRecipientsRefused 550: recusa definitiva' else '' end,'<'||n||'@homolog.test>','escala' from generate_series(1,80) n;
insert into apoio_tentativanaoconcluida (id,ocorrida_em,ato,natureza,motivo,pessoa,endereco,edital_id,inscricao_id,detalhe,correlacao,referencia)
select gen_random_uuid(),now()-n*interval '5 hours',(array['ANEXAR_DOCUMENTO','ENVIAR_INSCRICAO','RECORRER','APRESENTAR_DOCUMENTO'])[1+n%4],'recusa',(array['file_too_large','missing_required_documents','appeal_window_closed','file_is_an_image'])[1+n%4],'{s}','',i.edital_id,i.id,case when n%4=0 then '{{"tamanho":11534351}}'::jsonb else '{{}}' end,'escala','' from generate_series(1,220) n join lateral (select * from inscricoes_inscricao where identity_subject='{s}' order by md5(id::text||n) limit 1) i on true;
insert into auditoria_registroauditoria (event_id,occurred_at,actor_subject,permission,institution_scope,operation,aggregate_type,aggregate_id,previous_state,new_state,new_revision,reason,correlation_id,idempotency_key)
select gen_random_uuid(),now()-n*interval '7 hours','{s}','','cefor',(array['GRAVAR','ANEXAR','REMOVER'])[1+n%3],'Inscricao',i.id,'','RASCUNHO',n,'','escala','' from generate_series(1,320) n join lateral (select * from inscricoes_inscricao where identity_subject='{s}' order by md5(id::text||n) limit 1) i on true;""")
print(s)
