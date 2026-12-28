import os,sys,time; sys.path.insert(0,os.getcwd());
import django; django.setup()
from django.db import connection
from django.test.utils import CaptureQueriesContext
from processo_seletivo.classificacao.models import *
from processo_seletivo.classificacao.application.reproducao import reproduzir_ato, divergencias_da_reproducao
from processo_seletivo.classificacao.domain import desempate
from processo_seletivo.classificacao.domain.universo import por_identidade
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.resultados.models import ResultadoEtapa
for a in AtoDeOrdenacao.objects.filter(origem="COMPUTADO").order_by("emitido_em"):
    c=a.versao.content; p=por_identidade(c["profiles"],a.perfil_id); m=por_identidade(p["classificationMilestones"],a.marco_id); et={e["id"]:e for e in c["stages"]}
    with CaptureQueriesContext(connection) as q: r=reproduzir_ato(a)
    div=divergencias_da_reproducao(a,reproduzido=r); t=desempate.ordenar_com_trajetoria(r["posicoes"],m.get("tiebreakers") or [])
    grav={str(x.inscricao_id):next((d["criterionId"] for d in x.desempate if d["separated"]),None) for x in a.posicoes.all()}
    sep=sum(grav[x["inscricao_id"]]!=str((x["separado_por"] or {}).get("id") or None) and grav[x["inscricao_id"]]!=(x["separado_por"] or {}).get("id") for x in t)
    nomes=dict(Inscricao.objects.values_list("id","nome")); nomes={str(k):v for k,v in nomes.items()}
    errados=[]
    for x,y in zip(t,t[1:]):   # x à frente de y, com a mesma pontuação: qual critério separou o par?
        if x["pontuacao"]!=y["pontuacao"] or x["posicao"]==y["posicao"]: continue
        gx=[(z[0],z[1]["id"]) for z in x["trajetoria"]]; par=None
        for passo,cr,g in y["trajetoria"]:
            if passo=="separou" and desempate._valor_do_criterio(cr,x)!=desempate._valor_do_criterio(cr,y): par=cr; break
        if par and par["id"]!=grav[y["inscricao_id"]]: errados.append((nomes[x["inscricao_id"]],nomes[y["inscricao_id"]],par["type"],"gravado:",next(k["type"] for k in m["tiebreakers"] if k["id"]==grav[y["inscricao_id"]])))
    fora=Inscricao.objects.filter(edital=a.edital,profile_id=a.perfil_id,status="SUBMETIDA").exclude(pk__in=a.universo["participants"])
    if a.lista_id: fora=fora.filter(modality_id=a.lista_id)
    f=[(i.nome,[(et[str(x.etapa_id)]["name"],x.consequencia,x.motivo[:70]) for x in ResultadoEtapa.vigentes.filter(inscricao=i,consequencia__in=["ELIMINADA","RETIRADA_DA_RESERVA"])]) for i in fora]
    print(m["name"][:30],str(a.lista_id)[:4],"sucedido" if a.sucessores.exists() else "vigente",f"n={len(t)}+{len(r['sem_posicao'])}","divergências",len(div),"separador≠gravado",sep,f"{len(q)}q","| par≠gravado",errados,"| fora do universo",f)
# escala pura
import random; R=random.Random(1); L=[{"inscricao_id":str(i),"pontuacao":R.randint(0,60),"fatos":{"a":R.randint(0,30),"b":R.randint(0,400)},"pontuacoes":{}} for i in range(3000)]
cr=[{"id":"1","order":1,"type":"MAIOR_VALOR_DE_FATO","parameters":{"factId":"a"},"whenMissing":"ULTIMO_NO_CRITERIO"},{"id":"2","order":2,"type":"MENOR_VALOR_DE_FATO","parameters":{"factId":"b"},"whenMissing":"ULTIMO_NO_CRITERIO"}]
t0=time.time(); desempate.ordenar_com_trajetoria(L,cr); print("3000 pessoas:",round((time.time()-t0)*1000),"ms")
