import django,json,time
django.setup()
from datetime import date,datetime
from processo_seletivo.processos.models import Edital
from processo_seletivo.interface import forms
from processo_seletivo.editais.application.draft import replace_draft
from processo_seletivo.editais.domain import referencia as R
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.canonical import canonical_sha256
from processo_seletivo.interface.views import _pendencias
A=Actor('ana.elaboradora','cefor',frozenset({'edital:elaborar','edital:submeter','rascunho:ler'}))
def foto(e):
    return {k:json.loads(json.dumps(v,default=str,sort_keys=True)) for k,v in dict(perfis=forms.perfis_persistidos(e),etapas=forms.etapas_persistidas(e),secoes=forms.secoes_persistidas(e),docs=forms.documentos_persistidos(e)).items()}
def rep(num,alvo):
    e=Edital.objects.get(number=num,year=2027); ev=forms.eventos_persistidos(e); antes=foto(e)
    print('tipo do instante:',type(ev[0]['startAt']))
    iso=lambda v: v.isoformat() if isinstance(v,datetime) else v
    c={'schedule':[{**x,'startAt':iso(x['startAt']),'endAt':iso(x['endAt']) if x['endAt'] else None} for x in ev]}
    anc=next(x['id'] for x in ev if x['isRegistrationPeriod'])
    p0=_pendencias(e,ator=A); 
    novo=R.deslocar(c,ancora_id=anc,data=alvo)
    for a,b,m in zip(c['schedule'],novo['schedule'],R.datas_calculadas(c,ancora_id=anc,data=alvo,hoje=date(2026,12,29))):
        print('  ',a['description'][:50],'|',a['startAt'][:10],'->',b['startAt'][:16],(b['endAt'] or '')[:16],m.marcas)
    t=time.perf_counter()
    from django.utils.dateparse import parse_datetime as P
    replace_draft(actor=A,edital_id=e.id,expected_revision=e.revision,profiles=forms.perfis_persistidos(e),schedule=[{**x,'startAt':P(x['startAt']),'endAt':P(x['endAt']) if x['endAt'] else None} for x in novo['schedule']],stages=forms.etapas_persistidas(e),sections=forms.secoes_persistidas(e),document_requirements=forms.documentos_persistidos(e),correlation_id='auditoria',area='Reprogramação do Cronograma (experimento)')
    print('gravou em',round(time.perf_counter()-t,3),'s')
    e=Edital.objects.get(pk=e.pk); print('demais coleções iguais:',{k:foto(e)[k]==antes[k] for k in antes})
    p1=_pendencias(e,ator=A); f=lambda P:(len(P),sum(x['severidade']=='erro' for x in P),sum('schedule' in json.dumps(x,default=str) or x.get('etapa')=='cronograma' for x in P))
    print('pendências (total, impedem, do cronograma):',f(p0),'->',f(p1)); print([x['mensagem'][:110] for x in p1 if x.get('etapa')=='cronograma'])
rep('12',date(2027,3,1)); print('--- 28/2026, âncora com ano errado'); rep('13',date(2027,4,5))
