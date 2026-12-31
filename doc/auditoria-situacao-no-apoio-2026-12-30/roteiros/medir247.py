"""Consultas e tempo da página do Apoio com 1, 5, 12 e 30 inscrições de uma pessoa. Transação desfeita."""
import django; django.setup()
import re, statistics, time, sys
from collections import Counter
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.identidade.models import CandidateIdentity as I
from processo_seletivo.portal import views
from processo_seletivo.apoio.application import pessoa
from processo_seletivo.publicacoes.application.selectors import versoes_vigentes
from processo_seletivo.seguranca.domain import Actor
from django.utils import timezone
from processo_seletivo.shared.leitura_unica import leitura_unica
ORDEM="26p03 09p05 05p01 12p01 18p02 08p06 24p03 23p04 16p01 14p02 10p03 11p01 25p01 15p03 20p01 22p01 04p01 07p01 03p01 13p01 26p01 09p02 05p02 12p03 18p01 08p02 24p02 23p01 16p02 14p03".split()
def pk(x):
    n,p=x[:2],x[2:]; return Inscricao.objects.filter(edital__number="SIM"+n,edital__institution_scope="cefor").order_by("email").values_list("pk",flat=True)[max(0,int(p[1:])-1)]
ids=[pk(x) for x in ORDEM]; ator=Actor("silvia.moraes","cefor",frozenset({"apoio:consultar"}))
JUNTO="--so" not in sys.argv
class Desfaz(Exception): pass
def norma(s): return re.sub(r"IN \([^)]*\)","IN (…)",re.sub(r"'[^']*'(::\w+)?|\b\d+\b","?",s))
for n in (1,5,12,30):
    try:
        with transaction.atomic():
            conta=I.objects.get(subject=Inscricao.objects.get(pk=ids[0]).identity_subject)
            c=connection.cursor(); c.execute("drop index uq_inscricao_identidade_edital_perfil") if n==30 else None; c.execute("set local session_replication_role=replica"); Inscricao.objects.filter(pk__in=ids[:n]).update(identity_subject=conta.subject); c.execute("set local session_replication_role=origin")
            def pagina():
                if not JUNTO: return pessoa.ler(ator,conta)
                with leitura_unica():
                    pessoa.ler(ator,conta); rs=list(Inscricao.objects.select_related("edital__processo").filter(pk__in=ids[:n])); vs=versoes_vigentes(edital_ids={r.edital_id for r in rs})
                    for r in rs:
                        if r.status=="SUBMETIDA": views.ler_a_situacao(r,vs[r.edital_id],agora=timezone.now())
            pagina(); 
            with CaptureQueriesContext(connection) as q: pagina()
            t=[]
            for _ in range(5): a=time.perf_counter(); pagina(); t.append((time.perf_counter()-a)*1000)
            f=Counter(norma(x["sql"]) for x in q.captured_queries); print(f"{n:>3} | {len(q):>5} consultas | {statistics.median(t):>5.0f} ms | {len(f)} formas",flush=True)
            if n==12 and "-v" in sys.argv:
                for s,k in f.most_common(28): m=re.search(r'FROM "(\w+)"',s); print("   ",k,m and m.group(1),"|",re.sub(r"\s+"," ",s[s.find("WHERE"):])[:170])
            raise Desfaz
    except Desfaz: pass
