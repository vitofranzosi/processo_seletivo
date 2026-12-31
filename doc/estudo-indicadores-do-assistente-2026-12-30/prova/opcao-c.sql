\set ON_ERROR_STOP on
\timing on
create table troca(id uuid primary key default gen_random_uuid(), conversa uuid, ordem int, edital int, criada_em timestamptz, estado text, tipo text, esclareceu boolean, fontes jsonb);
create table uso(edital int, mes date, estado text, tipo text, esclareceu boolean, perguntas bigint, conversas bigint, unique nulls not distinct (edital, mes, estado, tipo, esclareceu));
create table parte(edital int, mes date, lugar text, respostas bigint, unique(edital, mes, lugar));
-- 20 mil conversas de 1 a 6 trocas em 120 dias; as que cruzam a meia-noite e o corte existem de propósito.
insert into troca(conversa,ordem,edital,criada_em,estado,tipo,esclareceu,fontes)
select c.id, o, c.n%3, now()-c.ha+o*interval '9 hours', (array['CONFERIDA','SUGESTAO','FALHA'])[1+(c.n+o)%3], (array['RESPONDIDA','NAO_INFORMA'])[1+(c.n*o)%2],
 (array[true,false,null])[1+(c.n+2*o)%3], jsonb_build_array(jsonb_build_object('lugar','S'||(c.n%7)), jsonb_build_object('lugar','S'||(c.n%7)), jsonb_build_object('lugar','T'||(o%4)))
from (select gen_random_uuid() id, n, random()*interval '120 days' ha from generate_series(1,20000) n) c, generate_series(1,1+c.n%6) o;
create view total as
 select sum(p) perguntas, sum(c) conversas, sum(s) sims from (
  select count(*) p, count(*) filter (where ordem=1) c, count(*) filter (where esclareceu) s from troca
  union all select sum(perguntas), sum(conversas), sum(perguntas) filter (where esclareceu) from uso) x;
create view partes as select sum(n) from (select count(*) n from (select distinct t.id, f->>'lugar' from troca t, jsonb_array_elements(t.fontes) f) d union all select sum(respostas) from parte) x;
create procedure limpar(corte timestamptz) language plpgsql as $$ begin
 with fora as (delete from troca where criada_em < corte returning *),
 a as (insert into uso select edital, date_trunc('month', criada_em at time zone 'America/Sao_Paulo')::date, estado, tipo, esclareceu, count(*), count(*) filter (where ordem=1) from fora group by 1,2,3,4,5
   on conflict (edital,mes,estado,tipo,esclareceu) do update set perguntas=uso.perguntas+excluded.perguntas, conversas=uso.conversas+excluded.conversas)
 insert into parte select edital, m, lugar, count(*) from (select distinct id, edital, date_trunc('month', criada_em at time zone 'America/Sao_Paulo')::date m, f->>'lugar' lugar from fora, jsonb_array_elements(fontes) f) d group by 1,2,3
   on conflict (edital,mes,lugar) do update set respostas=parte.respostas+excluded.respostas;
end $$;
select 'antes' q, count(distinct conversa) conversas_de_verdade from troca; select * from total; select * from partes;
call limpar(now()-interval '100 days'); select 'dia 1' q,* from total;
call limpar(now()-interval '100 days'); select 'repetida' q,* from total;
do $$ begin for d in 1..10 loop call limpar(now()-(100-d)*interval '1 day'); end loop; end $$;
select 'dez dias' q,* from total; select * from partes;
begin; call limpar(now()-interval '30 days'); rollback; select 'desfeita' q,* from total;
select count(*) linhas_restantes, min(criada_em) < now()-interval '90 days' and false as x from troca; select (select count(*) from uso) uso, (select count(*) from parte) parte;
