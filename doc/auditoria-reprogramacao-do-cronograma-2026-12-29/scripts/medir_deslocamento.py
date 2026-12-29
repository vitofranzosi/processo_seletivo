import django,json,glob,re,sys
django.setup()
from datetime import date,timedelta
from processo_seletivo.editais.importacao import traducao
from processo_seletivo.editais.domain import referencia as R
EX='../doc/biblioteca-de-modelos-2026-12-16/extracoes/'
F={date(2027,1,1),date(2027,2,8),date(2027,2,9),date(2027,3,26),date(2027,4,21),date(2027,5,1),date(2027,5,27),date(2027,9,7),date(2027,10,12),date(2027,11,2),date(2027,11,15),date(2027,11,20),date(2027,12,25)}
D='seg ter qua qui sex sáb dom'.split()
def prep(f):
    d=json.load(open(f)); t=traducao.traduzir(d,provisorio=True,destino={})
    s=[{**e,'startAt':e['startAt'].isoformat(),'endAt':e['endAt'].isoformat() if e['endAt'] else None} for e in t.payload['schedule']]
    return d,t,{'schedule':s}
def ds(c): return [(e['description'],k,R._local(e[k]).date()) for e in c['schedule'] for k in('startAt','endAt') if e[k]]
def fds(l): return sum(x[2].weekday()>=5 for x in l)
tot=0
for f in sorted(glob.glob(EX+'*.json')):
    d,t,c=prep(f); insc=next(e for e in c['schedule'] if e['isRegistrationPeriod']); o=ds(c); a0=R.data_nominal(c,insc['id']); tot+=len(o)
    ini=[R._local(e['startAt']).date() for e in c['schedule']]; pub=ini[0]
    inv=[c['schedule'][i]['description'][:45] for i in range(1,len(ini)) if ini[i]<ini[i-1]]
    span=(max(x[2] for x in o)-min(x[2] for x in o)).days
    print(f'\n{f[-16:-5]} eventos={len(c["schedule"])} datas={len(o)} ancora={a0} {D[a0.weekday()]} publicacao={pub} fds_origem={fds(o)} extensao={span}d inversoes={inv}')
    res=[]
    for alvo in (date(2027,3,1)+timedelta(i) for i in range(7)):
        n=ds(R.deslocar(c,ancora_id=insc['id'],data=alvo)); 
        assert [ (n[i][2]-o[i][2]).days for i in range(len(o))]==[(alvo-a0).days]*len(o)
        res.append(f'{D[alvo.weekday()]}:{fds(n)}fds/{sum(x[2] in F for x in n)}fer')
    print('   alvo 01-07/03/2027 ->',' '.join(res))
    # distribuição no ano inteiro
    same=[];oth=[];fer=[]
    for i in range(365):
        alvo=date(2027,1,1)+timedelta(i); n=ds(R.deslocar(c,ancora_id=insc['id'],data=alvo)); (same if alvo.weekday()==a0.weekday() else oth).append(fds(n))
        if alvo.weekday()==a0.weekday(): fer.append(sum(x[2] in F for x in n))
    print(f'   ano todo: mesmo dia da semana média fds={sum(same)/len(same):.1f}; outro dia média={sum(oth)/len(oth):.1f} max={max(oth)}; feriados nacionais média={sum(fer)/len(fer):.1f}')
    # textos
    anos={str(d['identificacao'].get('ano'))}|{str(x[2].year) for x in o}
    NORMA=re.compile(r'(lei|decreto|portaria|resolu|instru|n[º°])[^;]{0,60}$',re.I)
    hits=[]
    def add(onde,tx):
        for m in re.finditer(r'(?<![\d.])(%s)(?!\d)'%'|'.join(anos),tx or ''):
            pre=tx[max(0,m.start()-70):m.start()]
            hits.append((onde,'NORMA' if NORMA.search(pre) and not re.search(r'edital',pre[-15:],re.I) else 'CERTAME',(pre[-45:]+tx[m.start():m.end()+20]).replace('\n',' ')))
    for s in t.payload['sections']: add('seção '+s['key'],s['content'])
    for p in t.payload['profiles']:
        for k in('name','description','duties','workload'): add('perfil '+k,p[k])
        for r in p['requirements']: add('requisito',r)
    for x in t.payload['documentRequirements']: add('documento',x['name']+' '+x['instructions'])
    for x in t.payload['schedule']: add('evento',x['description'])
    u=list(dict.fromkeys(hits)); 
    for h in u: 
        if h[1]=='CERTAME': print('   TXT',h[0],'|',h[2])
    print('   normas citadas no mesmo ano (não são do certame):',sum(h[1]=='NORMA' for h in u))
print('total datas',tot)
