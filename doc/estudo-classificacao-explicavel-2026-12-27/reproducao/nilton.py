import os,sys; sys.path.insert(0,os.getcwd());
import django; django.setup()
from tests.conftest import ator_institucional
from processo_seletivo.processos.models import Edital
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.avaliacoes.application.avaliacao import concluir
from processo_seletivo.resultados.application.consolidacao import consolidar
e=Edital.objects.get(); v=e.versoes_consolidadas.latest("materialized_at"); T=next(s for s in v.content["stages"] if s["forma"]=="PONTUADA"); i=Inscricao.objects.get(nome="Nilton Lacerda")
vals=[("pontos",10),("pontos",10),("quantidade",30),("quantidade",0),("quantidade",0)]
concluir(ator=ator_institucional("joao"),edital=e,etapa_id=T["id"],inscricao_id=i.id,pontuacao=None,sentido=None,criterios=[{"criterionId":c["id"],t:str(q),"justificativa":""} for c,(t,q) in zip(T["criteria"],vals)],parecer="Conferido.",expected_revision=1,versao_reconhecida=v.id,correlation_id="estudo")
consolidar(actor=ator_institucional("maria"),processo_id=e.processo.id,edital_id=e.id,etapa_id=T["id"],inscricao_ids=[i.id],idempotency_key="consolidar-estudo-2",correlation_id="estudo"); print("consolidado: Nilton 50 pontos")
