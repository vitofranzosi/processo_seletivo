import django;django.setup()
from collections import defaultdict
from django.utils import timezone
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.apoio.application import possibilidades as p, resposta
from processo_seletivo.portal import views
g=defaultdict(list)
orig=views.ler_a_convocacao; visto={}
def esp(reg,*a,**k):
    r=orig(reg,*a,**k); visto[reg.pk]=r; return r
views.ler_a_convocacao=esp
ids=Convocacao.objects.values_list("inscricao_id",flat=True).distinct()
regs=list(Inscricao.objects.select_related("edital__processo").filter(pk__in=ids))
from django.db import connection
esc=[]
def olho(ex,sql,pr,many,ctx):
    if sql.split()[0] not in("SELECT",): esc.append(sql[:80])
    return ex(sql,pr,many,ctx)
with connection.execute_wrapper(olho):
  for r in regs:
    try: (s,)=p.ler([r])
    except Exception as e: g["ERRO "+repr(e)[:200]].append((r,"","")); continue
    f=next((i.frase for i in s.itens if i.ato=="convocacao"),"-")
    l=visto.get(r.pk); ca=l.como_atender if l else None
    t=[x for x in resposta.da_inscricao(s).split("\n\n") if "convoca" in x or "correção" in x]
    k=(ca.situacao+" | "+str(ca.titulo_do_bloco)) if ca else "sem leitura (desfecho/renúncia)"
    import re
    g[(k,re.sub(r"\d{2}/\d{2}/\d{4} às \d+h\d+","DATA",f),re.sub(r"\d{2}/\d{2}/\d{4} às \d+h\d+","DATA"," // ".join(t)))].append(r)
print(len(regs),"escritas:",esc)
for k,v in sorted(g.items(),key=str):
    print(f"\n[{len(v)}] PORTAL {k[0]}\n   APOIO  {k[1]}\n   RESP.  {k[2]}\n   ex. {v[0].email if hasattr(v[0],'email') else v[0]} {v[0].edital.institution_scope if hasattr(v[0],'email') else ''}")
