"""Cruza situações-base com resultados e estados finais, e põe portal e Apoio lado a lado. Tudo em transação desfeita."""
import django; django.setup()
import uuid, sys
from datetime import timedelta
from unittest import mock
from django.db import transaction
from django.test import RequestFactory
from django.utils import timezone
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.identidade.models import CandidateIdentity as I
from processo_seletivo.portal import views
from processo_seletivo.apoio.application import pessoa, possibilidades, resposta
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.publicacoes.application.selectors import versoes_vigentes
f=views.acompanhamento
while hasattr(f,"__wrapped__"): f=f.__wrapped__
def reg(n,p): return Inscricao.objects.select_related("edital__processo").get(edital__number=n,email__startswith=f"cefor-c{n[3:]}r1{p}@",edital__institution_scope="cefor")
def portal(r):
    i=I.objects.get(subject=r.identity_subject); v=versoes_vigentes(edital_ids={r.edital_id})[r.edital_id]; g={}
    with mock.patch.object(views,"_inscricao_do_titular",lambda *a,**k:(r,i,v)), mock.patch.object(views,"render",lambda q,t,c:g.update(c)): f(RequestFactory().get("/"),r.pk)
    return g["situacao"]
class Desfaz(Exception): pass
def desf(r,especie):
    m=DesfechoDaConvocacao.objects.first(); c=Convocacao.objects.filter(inscricao=r,sucessoras__isnull=True).first()
    m.pk=uuid.uuid4(); m._state.adding=True; m.convocacao=c; m.especie=especie; m.fundamento="Fundamento fictício."; m.desfecho_anterior=None
    for a in ("efeito","efeito_id"): 
        pass
    m.save(force_insert=True)
def vence(r):
    from django.db import connection
    connection.cursor().execute("set local session_replication_role=replica"); Convocacao.objects.filter(inscricao=r).update(vencimento=timezone.now()-timedelta(days=1)); connection.cursor().execute("set local session_replication_role=origin")
def st(r,**k):
    if "p" in k: r.edital.processo.status=k["p"]
    if "e" in k: r.edital.status=k["e"]
MUT={"—":lambda r:None,"proc ENCERRADO":lambda r:st(r,p="ENCERRADO",e="ENCERRADO"),"edital ENCERRADO":lambda r:st(r,e="ENCERRADO"),"edital CANCELADO":lambda r:st(r,e="CANCELADO"),"proc CANCELADO":lambda r:st(r,p="CANCELADO",e="CANCELADO")}
CH={"vencida":vence,**{e:(lambda r,e=e:desf(r,e)) for e in ("ACEITE","INDEFERIMENTO","NAO_ATENDIMENTO","DESISTENCIA_EXPRESSA","RECLASSIFICACAO")},"ACEITE + proc encerrado":lambda r:(desf(r,"ACEITE"),st(r,p="ENCERRADO",e="ENCERRADO"))}
BASES=[("SIM05","p02",0),("SIM08","p02",0),("SIM09","p05",0),("SIM18","p02",0),("SIM02","",0),("SIM11","p01",1),("SIM12","p01",1),("SIM24","p03",1),("SIM25","p01",1),("SIM26","p03",1),("SIM26","p02",1)]
for n,p,ch in BASES:
    if n=="SIM02": base=Inscricao.objects.select_related("edital__processo").get(email="tadeu.gusmao@exemplo.test"); 
    else: base=reg(n,p)
    for nome,m in {**MUT,**(CH if ch else {})}.items():
        try:
            with transaction.atomic():
                r=Inscricao.objects.select_related("edital__processo").get(pk=base.pk)
                try: m(r)
                except Exception as x: print("##",n,p,nome,"NAO MONTOU",str(x)[:120]); raise Desfaz
                s=portal(r) if r.status=="SUBMETIDA" else None
                (a,)=possibilidades.ler([r]); fr=pessoa.frases_da_situacao([a]); tx=resposta.da_inscricao(a).split("\n\n")
                print(f"## {n} {p} | {nome}\n PORTAL {s.rotulo if s else '-'} | {(s.o_que_fazer.principal+' '+s.o_que_fazer.conclusao) if s else ''} | prazo {bool(s and s.o_que_fazer.prazo)} | recurso {len(s.o_que_fazer.recurso) if s else 0}")
                for i in a.itens: print("  ","✓" if i.pode else "–",i.ato,":",i.frase[:230])
                print("   RESUMO",len(fr),"| RESPOSTA:"," / ".join(t for t in tx[1:] if "comprovante pode" not in t and "foi enviada em" not in t)[:420]); raise Desfaz
        except Desfaz: pass
        except Exception as x: print("##",n,p,nome,"ERRO",type(x).__name__,str(x)[:200])
