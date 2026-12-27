"""Extrai do motor real, só com leitura, tudo o que os protótipos mostram."""
import os,sys,json; sys.path.insert(0,os.getcwd());
import django; django.setup()
from processo_seletivo.processos.models import Edital
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.classificacao.models import *
from processo_seletivo.classificacao.application import previa
from processo_seletivo.classificacao.application.calculo import calcular_ordem
from processo_seletivo.classificacao.domain import desempate, faixa
from processo_seletivo.interface.previa_da_classificacao import apurar_recortes_com
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import criterio_por_extenso, por_identificador
saida=sys.argv[1]; e=Edital.objects.get(); c=effective_version(edital_id=e.id).content; P=c["profiles"][0]
et={s["id"]:s for s in c["stages"]}; mods={m["id"]:m["name"] for m in P["competitionModalities"]}; quadro={l["modalityId"]:l["immediateVacancies"] for l in P["vacancyTable"]}
prot=dict((str(i),(n,p)) for i,n,p in Inscricao.objects.values_list("id","nome","protocolo"))
def s(v): return None if v is None else (v.isoformat() if hasattr(v,"isoformat") else str(v))
out={"edital":f"{e.number}/{e.year}","perfil":P["name"],"quadro":{str(k):v for k,v in quadro.items()},"mods":mods,"etapas":[{k:s_.get(k) for k in("id","name","forma","weight","minimumScore","eliminatory","order")} for s_ in c["stages"]],"marcos":[]}
for m in P["classificationMilestones"]:
    fatos=por_identificador(P["declaredFacts"]); sorteia=m.get("orderProduction")=="POR_SORTEIO"
    crs=sorted(m.get("tiebreakers") or [],key=lambda x:x["order"]); regra=faixa.normalizar(m.get("cutRule"))
    M={"id":m["id"],"nome":m["name"],"operacao":m.get("operation"),"arred":m.get("rounding"),"etapas":m["stages"],"criterios":[{"id":x["id"],"tipo":x["type"],"texto":criterio_por_extenso(x,por_identificador(c["stages"]),fatos)} for x in crs],"regra":regra,"reversao":P.get("vacancyReversion"),"listas":[]}; ent=[]
    for lista in quadro:
        if sorteia:
            from processo_seletivo.sorteios.models import Sorteio
            from processo_seletivo.sorteios.application.verificacao import reproduzir
            so=Sorteio.objects.get(ato__marco_id=m["id"],ato__lista_id=lista,ato__sucessores__isnull=True); ordem,ch,met,sem=reproduzir(so)
            num={p.numero_publico:str(p.inscricao_id) for p in so.relacao.participantes.all()}
            r=[{"inscricao_id":num[n],"posicao":i+1,"pontuacao":None,"empate_residual":False,"modalidade_id":s(Inscricao.objects.get(pk=num[n]).modality_id),"numero":n,"chave":ch[n],"trajetoria":[],"grupo_da_pontuacao":[1]} for i,n in enumerate(ordem)]; sem=[]; res={}
            M["semente"]=so.semente if hasattr(so,"semente") else ""; 
        else:
            pr=calcular_ordem(edital=e,perfil_id=P["id"],marco_id=m["id"],lista_id=lista); r=desempate.ordenar_com_trajetoria(pr["posicoes"],crs); sem=pr["sem_posicao"]
        alvo=int(regra["targetCount"]) if regra["targetKind"]==faixa.ALVO_FIXO else quadro[lista]
        corte=previa.corte_da_ordem(regra,r,sem,alvo=alvo,suplentes=regra["surplusCount"])
        ent.append(previa.entrada_da_rodada(lista,quadro[lista],r,sem,corte)); dentro=set(corte.get("progrediram") or [])
        linhas=[]
        for k,x in enumerate(r):
            i=x["inscricao_id"]; par=None
            if k and r[k-1]["pontuacao"]==x["pontuacao"] and not sorteia:
                y=r[k-1]; iguais=[]
                for cr in crs:
                    a,b=desempate._valor_do_criterio(cr,y),desempate._valor_do_criterio(cr,x)
                    aplicado=any(t[1]["id"]==cr["id"] for t in x["trajetoria"])
                    if not aplicado: break
                    if a!=b: par={"criterio":cr["id"],"frente":s(a),"este":s(b),"iguais":iguais}; break
                    iguais.append({"criterio":cr["id"],"valor":s(a)})
                else: par={"criterio":None,"iguais":iguais}
            linhas.append({"id":i,"nome":prot[i][0],"prot":prot[i][1],"pos":x["posicao"],"pts":s(x["pontuacao"]),"mod":x["modalidade_id"],"residual":x["empate_residual"],"dentro":i in dentro,"par":par,"grupo":len(x["grupo_da_pontuacao"]),"valores":{cr["id"]:s(desempate._valor_do_criterio(cr,x)) for cr in crs} if not sorteia else {},"notas":{a:s(b) for a,b in (x.get("pontuacoes") or {}).items()},**({"numero":x["numero"],"chave":x["chave"]} if sorteia else {})})
        cons={i for i in [x["id"] for x in linhas]+[z["inscricao_id"] for z in sem]}
        q=Inscricao.objects.filter(edital=e,profile_id=P["id"],status="SUBMETIDA").exclude(pk__in=cons); q=q.filter(modality_id=lista) if lista else q
        fora=[]
        for i in q:
            z=[x for x in ResultadoEtapa.vigentes.filter(inscricao=i,consequencia__in=["ELIMINADA","RETIRADA_DA_RESERVA"])]; z.sort(key=lambda x:et[str(x.etapa_id)]["order"])
            if z: mot=f"{z[0].get_consequencia_display()} na Etapa {et[str(z[0].etapa_id)]['name']}: {z[0].motivo}"
            else:
                ic=[x for x in ItemDoCorte.objects.filter(inscricao=i,corte__edital=e,corte__sucessores=None).select_related("corte")]; mot="Fora da faixa: "+"; ".join(f"{x.posicao}ª na {mods.get(str(x.corte.lista_id),'ampla concorrência')}" for x in ic)
            fora.append({"nome":i.nome,"prot":i.protocolo,"motivo":mot})
        M["listas"].append({"id":lista,"nome":mods.get(lista,"Ampla concorrência"),"vagas":quadro[lista],"alvo":alvo,"suplentes":regra["surplusCount"],"corte":{k:v for k,v in corte.items() if k in("recusado","posicao","quantas","ultima","sem_linha")},"linhas":linhas,"sem":[{"nome":prot[z["inscricao_id"]][0],"prot":prot[z["inscricao_id"]][1],"cons":z["consequencia"],"motivo":z["motivo"]} for z in sem],"fora":fora})
    rod=apurar_recortes_com(P.get("vacancyReversion"))(ent)
    for L in M["listas"]:
        a=rod["recortes"][L["id"]]; oc={str(x) for x in a.get("ocupam_pela_ampla",[])}|({str(x) for x in a.get("ocupantes") or []} if L["id"] is None else set())
        L["ocupacao"]={k:(sorted(str(z) for z in v) if isinstance(v,(set,frozenset)) else v) for k,v in a.items()}
        for x in L["linhas"]: x["pela_ampla"]=x["id"] in oc
    M["atos"]=[{"lista":s(a.lista_id),"em":s(a.emitido_em),"por":a.emitido_por,"vigente":not a.sucessores.exists(),"motivo":a.motivo_da_sucessao} for a in AtoDeOrdenacao.objects.filter(marco_id=m["id"]).order_by("emitido_em")]
    out["marcos"].append(M)
out["barema"]={}
for t in c["stages"]:
    if t.get("criteria"):
        out["baremaCriterios"]=[{"id":x["id"],"nome":x["name"],"max":x["maximumScore"],"un":x.get("pointsPerUnit"),"unidade":x.get("unitLabel")} for x in t["criteria"]]
        for r in ResultadoEtapa.vigentes.filter(etapa_id=t["id"]).select_related("avaliacao"):
            if r.avaliacao: out["barema"][str(r.inscricao_id)]=[[x["quantidade"],x["parcela"]] for x in r.avaliacao.criterios]
json.dump(out,open(saida,"w"),ensure_ascii=False,default=str); print(saida,[ (M["nome"],[(L["nome"],len(L["linhas"]),len(L["sem"]),len(L["fora"]),L["corte"],{k:v for k,v in L["ocupacao"].items() if isinstance(v,(int,str))}) for L in M["listas"]]) for M in out["marcos"]])
