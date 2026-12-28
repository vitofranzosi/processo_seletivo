import os,sys,json; sys.path.insert(0,os.getcwd());
import django; django.setup()
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.classificacao.models import *
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.processos.models import Edital
e=Edital.objects.get(); c=effective_version(edital_id=e.id).content; et={s["id"]:s for s in c["stages"]}; P=c["profiles"][0]; mc={m["id"]:m["name"] for m in P["classificationMilestones"]}; md={m["id"]:m["name"] for m in P["competitionModalities"]}; md[None]=md["None"]="Ampla concorrência"
s=lambda v: None if v is None else str(v)
o={}
for i in Inscricao.objects.filter(status="SUBMETIDA"):
    o[i.nome]={"prot":i.protocolo,"id":str(i.id),"mod":md.get(s(i.modality_id)),
     "res":sorted([[et[str(r.etapa_id)]["order"],et[str(r.etapa_id)]["name"],s(r.pontuacao),r.get_consequencia_display(),r.motivo,r.origem,r.consolidado_em.strftime("%d/%m/%Y"),s(r.resultado_anterior and r.resultado_anterior.pontuacao)] for r in ResultadoEtapa.vigentes.filter(inscricao=i)]),
     "pos":[[mc[str(x.ato.marco_id)],md[s(x.ato.lista_id)],x.posicao,s(x.pontuacao_combinada),x.motivo,x.desempate] for x in PosicaoNaOrdem.objects.filter(inscricao=i,ato__sucessores=None).select_related("ato")],
     "corte":[[mc[str(x.corte.marco_id)],md[s(x.corte.lista_id)],x.posicao,x.consequencia,x.motivo] for x in ItemDoCorte.objects.filter(inscricao=i,corte__sucessores=None).select_related("corte")],
     "conv":[[md[s(getattr(x,"lista_id",None))],str(x)] for x in Convocacao.objects.filter(inscricao=i)]}
ant=AtoDeOrdenacao.objects.filter(sucessores__isnull=False).first(); suc=ant.sucessores.first()
A={str(x.inscricao_id):(x.posicao,s(x.pontuacao_combinada),x.inscricao.nome) for x in ant.posicoes.all()}; B={str(x.inscricao_id):(x.posicao,s(x.pontuacao_combinada),x.inscricao.nome) for x in suc.posicoes.all()}
dif=[(A[k][2],A[k][0],A[k][1],B[k][0],B[k][1]) for k in B if A[k][:2]!=B[k][:2]]
json.dump({"p":o,"dif":dif},open(sys.argv[1],"w"),ensure_ascii=False,default=str); print(dif)
for n in("Sofia Arruda","João Benedito","Marina Couto","Patrícia Nogueira","Gustavo Lemos"): print(n,json.dumps(o[n],ensure_ascii=False)[:1500])
