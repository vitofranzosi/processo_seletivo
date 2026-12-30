"""Consultas e tempo com 1, 5, 12 e 30 inscrições de uma pessoa, numa mistura de fases. Transação desfeita."""
import django; django.setup()
import re, statistics, time, sys
from collections import Counter
from unittest import mock
from django.db import connection, transaction
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.identidade.models import CandidateIdentity as I
from processo_seletivo.portal import views
from processo_seletivo.apoio.application import pessoa, possibilidades
from processo_seletivo.publicacoes.application.selectors import versoes_vigentes
from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.domain import Actor
f=views.acompanhamento
while hasattr(f,"__wrapped__"): f=f.__wrapped__
ORDEM="26p03 09p05 05p01 12p01 18p02 08p06 24p03 23p04 16p01 14p02 10p03 11p01 25p01 15p03 20p01 22p01 04p01 07p01 03p01 13p01 26p01 09p02 05p02 12p03 18p01 08p02 24p02 23p01 16p02 14p03".split()
def pk(x):
    n,p=x[:2],x[2:]; return Inscricao.objects.filter(edital__number="SIM"+n,edital__institution_scope="cefor").order_by("email").values_list("pk",flat=True)[max(0,int(p[1:])-1)]
def situacao_ingenua(r,i,v):
    g={}
    with mock.patch.object(views,"_inscricao_do_titular",lambda *a,**k:(r,i,v)), mock.patch.object(views,"render",lambda q,t,c:g.update(c)): f(RequestFactory().get("/"),r.pk)
    return g["situacao"]
def norma(s): return re.sub(r"IN \([^)]*\)","IN (…)",re.sub(r"'[^']*'(::\w+)?|\b\d+\b","?",s))
def medir(nome,fn,n):
    fn(); connection.queries_log.clear()
    with CaptureQueriesContext(connection) as q: fn()
    t=[]
    for _ in range(5): a=time.perf_counter(); fn(); t.append((time.perf_counter()-a)*1000)
    formas=Counter(norma(x["sql"]) for x in q.captured_queries); exatas=Counter(x["sql"] for x in q.captured_queries)
    print(f"{n:>3} | {nome:<34} | {len(q):>5} consultas | {statistics.median(t):>7.0f} ms | {len(formas):>3} formas distintas | {len(q)-len(exatas):>4} repetidas idênticas",flush=True); return q
ids=[pk(x) for x in ORDEM]; assert len(set(ids))==30,len(set(ids))
ator=Actor("silvia.moraes","cefor",frozenset({"apoio:consultar"}))
class Desfaz(Exception): pass
# Prova de conceito: cada leitura guardada só durante uma consulta da página (nada muda no produto).
import importlib, contextlib
ALVOS=[("processo_seletivo.publicacoes.application.selectors","effective_version"),("processo_seletivo.divulgacao.application.selectors","situacoes_do_candidato"),("processo_seletivo.resultados.application.selectors","resultados_visiveis"),
 ("processo_seletivo.inscricoes.application.suspensao","suspensao_aberta"),("processo_seletivo.convocacao.application.documentos","leitura_da_chamada"),("processo_seletivo.recursos.application.interpor","objetos_recorriveis"),
 ("processo_seletivo.recursos.application.interpor","_janelas_pertinentes"),("processo_seletivo.recursos.application.interpor","_resultado"),("processo_seletivo.convocacao.application.renuncia","validas_por_inscricao"),("processo_seletivo.convocacao.application.selectors","vigentes_por_inscricao")]
def chave(a):
    if hasattr(a,"pk"): return (type(a).__name__,a.pk)
    if isinstance(a,(list,tuple,set,frozenset)): return tuple(sorted(map(str,a)))
    if hasattr(a,"isoformat"): return "agora"
    return str(a)
@contextlib.contextmanager
def lendo_uma_vez():
    feitos=[]
    for m,n in ALVOS:
        try: o=getattr(importlib.import_module(m),n)
        except (ImportError,AttributeError) as x: print("sem",m,n); continue
        guarda={}
        def f(*a,_o=o,_g=guarda,**k):
            c=(tuple(map(chave,a)),tuple((x,chave(y)) for x,y in sorted(k.items())))
            if c not in _g: _g[c]=_o(*a,**k)
            return _g[c]
        for mod in list(sys.modules.values()):
            if getattr(mod,"__name__","").startswith("processo_seletivo") and mod.__dict__.get(n) is o: setattr(mod,n,f); feitos.append((mod,n,o))
    try: yield
    finally:
        for mod,n,o in feitos: setattr(mod,n,o)
for n in map(int,(sys.argv[1:] or ["1","5","12","30"])):
    try:
        with transaction.atomic():
            conta=I.objects.get(subject=Inscricao.objects.get(pk=ids[0]).identity_subject)
            c=connection.cursor(); c.execute("drop index uq_inscricao_identidade_edital_perfil") if n==30 else None; c.execute("set local session_replication_role=replica"); Inscricao.objects.filter(pk__in=ids[:n]).update(identity_subject=conta.subject); c.execute("set local session_replication_role=origin")
            def regs(): return list(Inscricao.objects.select_related("edital__processo").filter(pk__in=ids[:n]))
            medir("página do Apoio hoje (leitura)",lambda: pessoa.ler(ator,conta),n)
            medir("  só o que ela pode fazer",lambda: possibilidades.ler(regs()),n)
            def ingenua():
                rs=regs(); vs=versoes_vigentes(edital_ids={r.edital_id for r in rs})
                for r in rs: 
                    if r.status=="SUBMETIDA": situacao_ingenua(r,conta,vs[r.edital_id])
            q=medir("situação do portal, uma a uma",ingenua,n)
            def juntas(): pessoa.ler(ator,conta); ingenua()
            j=medir("as duas, sem compartilhar",juntas,n)
            ex=Counter(x["sql"] for x in j.captured_queries); fj=Counter(norma(x["sql"]) for x in j.captured_queries)
            por=[k for k in fj.values()]; print(f"{n:>3} |   as duas, cada leitura uma vez só     | {len(ex):>5} consultas; em lote (uma por forma): {len(fj)}",flush=True)
            def uma_vez():
                with lendo_uma_vez(): juntas()
            u=medir("as duas, lendo uma vez (prova)",uma_vez,n)
            if n==12:
                fm=Counter(norma(x["sql"]) for x in u.captured_queries)
                for s,k in fm.most_common(12): m=re.search(r'FROM "(\w+)"',s); print("       ",k,m and m.group(1),"|",re.sub(r"\s+"," ",s[s.find("WHERE"):])[:150])
            raise Desfaz
    except Desfaz: pass
