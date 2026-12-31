"""Só para o protótipo e a conferência: o que o portal já calcula para cada pessoa, em JSON. Só leitura."""
import django; django.setup()
import json, sys
from unittest import mock
from django.test import RequestFactory
from django.utils import timezone
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.inscricoes.application.rascunho import nome_da_modalidade
from processo_seletivo.identidade.models import CandidateIdentity as I
from processo_seletivo.portal import views
from processo_seletivo.convocacao.models import Convocacao, ConferenciaDeDocumento
from processo_seletivo.publicacoes.application import atendimento
from processo_seletivo.publicacoes.application.selectors import versoes_vigentes
f=views.acompanhamento
while hasattr(f,"__wrapped__"): f=f.__wrapped__
def d(q): return timezone.localtime(q).strftime("%d/%m/%Y às %Hh%M") if q else ""
def iso(q): return timezone.localtime(q).isoformat() if q else ""
def txt(x): return getattr(x,"texto",x)
def ler(r):
    i=I.objects.get(subject=r.identity_subject); v=versoes_vigentes(edital_ids={r.edital_id})[r.edital_id]; e=r.edital
    o=dict(edital=f"{e.number}/{e.year}",titulo=e.titulo if hasattr(e,"titulo") else getattr(e,"title",""),status=r.status,protocolo=r.protocolo or "",enviada=d(r.submitted_at),modalidade=nome_da_modalidade(v.content,r.profile_id,r.modality_id),
      perfil=views._perfil_legivel(views._perfil_do_conteudo(v.content,r.profile_id))["nome"],canal=str(atendimento.do_edital(e).canal()),ev=[])
    if r.status!="SUBMETIDA": return o
    g={}
    with mock.patch.object(views,"_inscricao_do_titular",lambda *a,**k:(r,i,v)), mock.patch.object(views,"render",lambda q,t,c:g.update(c)): f(RequestFactory().get("/"),r.pk)
    s=g["situacao"]; a=s.o_que_fazer
    o.update(codigo=s.codigo,rotulo=s.rotulo,provisoria=s.provisoria,porque=[txt(x) for x in s.porque],fazer=a.principal,prazo=d(a.prazo),consequencia=a.consequencia,canal_da_chamada=a.canal,reserva=a.reserva,secundaria=a.secundaria,conclusao=a.conclusao,
      recurso=[dict(rotulo=x["rotulo"],ate=d(x["fecha_em"])) for x in a.recurso],retificado=bool(g["retificado"]),horarios=[str(h) for h in g["horarios"]],recursos=[dict(p=x["protocolo"],q=d(x["interposto_em"]),s=str(x.get("situacao",""))) for x in g["meus_recursos"]],prazo_do_passo=s.prazo_do_passo)
    for c in g["resultados_divulgados"]: o["ev"].append((str(c.get("publicada_em") or c.get("publicado_em") or ""),"cartao",{k:str(x)[:90] for k,x in c.items()}))
    for x in g["meus_recursos"]: o["ev"].append((iso(x["interposto_em"]),"recurso",x["protocolo"]))
    for c in Convocacao.objects.filter(inscricao=r):
        o["ev"].append((iso(c.criado_em),"Foi convocada",f"{c.get_especie_display()}, {c.chamada}ª chamada. Prazo até {d(c.vencimento)}."))
        for k in c.desfechos.all(): o["ev"].append((iso(k.registrado_em if hasattr(k,"registrado_em") else k.criado_em),"A comissão registrou o resultado: "+k.get_especie_display(),k.fundamento))
    try:
        from django.test import Client
    except ImportError: pass
    for k in ConferenciaDeDocumento.objects.filter(item__inscricao=r).select_related("item"): o["ev"].append((iso(k.conferido_em),"A comissão conferiu um documento: "+k.get_resultado_display(),k.motivo))
    return o
if __name__=="__main__":
    saida={}
    for q in ["c11r1p01","c12r1p01","c12r1p02","c16r1p03","c16r1p01","c18r1p02","c09r1p05","c08r1p03","c08r1p06","c26r1p03","c26r1p02","c26r1p01","c24r1p03","c23r1p02","c23r1p04","c05r1p01","c15r1p03","c10r1p03"]:
        saida[q]=[ler(Inscricao.objects.get(email__startswith="cefor-"+q+"@",edital__institution_scope="cefor"))]
    for m in ["nadia.quintela@exemplo.test","tadeu.gusmao@exemplo.test","caio.brandt@exemplo.test"]:
        saida[m]=[ler(r) for r in Inscricao.objects.filter(email=m)]
    saida["valentina"]=[ler(r) for r in Inscricao.objects.filter(nome__startswith="Valentina").order_by("edital__number")]
    saida["marina"]=[ler(r) for r in Inscricao.objects.filter(email="marina.prado@exemplo.test").order_by("edital__number")]
    json.dump(saida,open(sys.argv[1],"w"),ensure_ascii=False,indent=1,default=str)
