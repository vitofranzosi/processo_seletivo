"""Só leitura: o que o portal mostra a cada pessoa e o que o Apoio diz, em JSON, para o protótipo da 247."""
import django; django.setup()
import json, re, sys
from unittest import mock
from django.template.loader import render_to_string
from django.test import RequestFactory
from django.utils import timezone
from processo_seletivo.apoio.application import possibilidades
from processo_seletivo.convocacao.models import ConferenciaDeDocumento, Convocacao, RenunciaAVaga
from processo_seletivo.convocacao.application.selectors import vigentes_por_inscricao
from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.application.rascunho import nome_da_modalidade, requisitos_da_inscricao
from processo_seletivo.inscricoes.models import Inscricao, CancelamentoDaInscricao
from processo_seletivo.portal import views, leitura
from processo_seletivo.publicacoes.application import atendimento
from processo_seletivo.publicacoes.application.selectors import versoes_vigentes
from processo_seletivo.recursos.application import interpor
from processo_seletivo.recursos.models import Recurso
from processo_seletivo.divulgacao.models import PublicacaoDaEtapa
f=views.acompanhamento
while hasattr(f,"__wrapped__"): f=f.__wrapped__
agora=timezone.now()
def LOCAL(c):
    h=render_to_string("portal/_horario_da_inscricao.html",{"horarios":[c]}); m=re.search(r"Local</dt>\s*<dd>(.*?)</dd>",h,re.S); return re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",m.group(1))).strip() if m else "o que o Edital indica"
def d(q): return timezone.localtime(q).strftime("%d/%m/%Y às %Hh%M") if q else ""
def dia(q): return timezone.localtime(q).strftime("%d/%m/%Y") if q else ""
def corta(h,ini,fim="</section>"):
    a=h.find(ini); return "" if a<0 else h[a:h.find(fim,a)+len(fim)]
def ler(r,identidade):
    e=r.edital; v=versoes_vigentes(edital_ids={r.edital_id})[r.edital_id]; ev=[]
    (p,)=possibilidades.ler([r],agora=agora); perfil=views._perfil_do_conteudo(v.content,r.profile_id)
    o=dict(edital=f"{e.number}/{e.year}",titulo=(e.title or ""),status=r.status,protocolo=r.protocolo or "",enviada=d(r.submitted_at),comecada=d(r.created_at),perfil=views._perfil_legivel(perfil)["nome"],modalidade=nome_da_modalidade(v.content,r.profile_id,r.modality_id),
      canal=str(atendimento.do_edital(e).canal()),itens=[dict(ato=i.ato,pode=i.pode,frase=i.frase,prazo=i.prazo.isoformat() if i.prazo else "",recursos=i.recursos) for i in p.itens],efeito=p.efeito,resultado=p.resultado,renunciou=p.renunciou,ev=ev)
    nomes={str(q["id"]):q.get("name","") for q in requisitos_da_inscricao(v.content,r)}
    o["documentos"]=[f"{nomes.get(str(x.requirement_id),'Documento')}, {'vale o arquivo de '+d(x.uploaded_at)}" for x in r.documentos.all()]
    crono=leitura.cronograma(v.content,agora,suspensao=None); fut=[x for x in crono if x["inicio"] and x["inicio"]>agora]
    o["proximas"]=[f"{x['nome'].rstrip('.')}: {dia(x['inicio'])}"+(f" a {dia(x['fim'])}" if x["fim"] and dia(x["fim"])!=dia(x["inicio"]) else "") for x in fut[:3]]
    if r.status=="CANCELADA":
        c=CancelamentoDaInscricao.objects.filter(inscricao=r).first(); o["cancelada"]=d(getattr(c,"cancelada_em",None) or getattr(c,"criado_em",None) or getattr(c,"confirmado_em",None))
        from processo_seletivo.inscricoes.domain.periodo import periodo_de_inscricoes, ABERTO
        per=periodo_de_inscricoes(v.content,agora,suspensao=None); o["recomeca"]=d(per.fim) if per.estado==ABERTO else ""
    if r.status!="SUBMETIDA": return o
    g={}; req=RequestFactory().get("/")
    with mock.patch.object(views,"_inscricao_do_titular",lambda *a,**k:(r,identidade,v)), mock.patch.object(views,"render",lambda q,t,c:g.update(c)): f(req,r.pk)
    s=g["situacao"]; h=render_to_string("portal/acompanhamento.html",g|{"request":req})
    o.update(codigo=s.codigo,rotulo=s.rotulo,provisoria=s.provisoria,prazo=(s.o_que_fazer.prazo.isoformat() if s.o_que_fazer.prazo else ""),prazo_do_passo=s.prazo_do_passo,fazer=s.o_que_fazer.principal,
      bloco=corta(h,'<section class="situacao-da-inscricao"'),retificado=bool(g["retificado"]),horarios=corta(h,'<section class="horario') or "",cartoes=[dict(lista=c["lista"],marco=c["marco"],natureza=c["natureza_rotulo"],posicao=c["posicao"],compartilhada=c["compartilhada"],pontuacao=str(c["pontuacao"] or ""),em=dia(c["publicacao"].publicado_em)) for c in g["resultados_divulgados"]])
    for c in g["horarios"]:
        x=c.vigente; o.setdefault("agenda",[]).append(f"{c.etapa}: {d(x.inicio)}. Local: {LOCAL(c)}." if x else f"{c.etapa}: sem horário publicado")
    ch=vigentes_por_inscricao([r.pk]).get(r.pk)
    if ch is not None:
        a=views.ler_a_convocacao(r,v,ch,agora=agora).como_atender; m=a.por_outro_meio
        o["conv"]=dict(situacao=a.situacao,ressalva=a.ressalva,passos=[(x.nome,x.estado,x.marca) for x in a.passos],frases=list(a.frases),meio=dict(titulo=m.titulo,rotulo=m.rotulo,linhas=[list(l) for l in m.linhas]) if m else None)
    for c in g["resultados_divulgados"]: ev.append((c["publicacao"].publicado_em.isoformat(),"inst",f"Publicou o {c['natureza_rotulo'].lower()} de {c['marco']}",f"{c['lista']}: "+(f"{c['posicao']}º lugar" if c["classificada"] else "sem posição")))
    for x in PublicacaoDaEtapa.objects.filter(desfechos__inscricao=r).distinct() if hasattr(PublicacaoDaEtapa,"desfechos") else []: ev.append((x.publicado_em.isoformat(),"inst",f"Publicou o resultado {x.get_natureza_display().lower()} da etapa",""))
    o["recursos"]=[]
    for x in Recurso.objects.filter(inscricao=r).prefetch_related("juizos","decisoes"):
        ev.append((x.interposto_em.isoformat(),"pessoa","Recorreu",f"Protocolo {x.protocolo}"))
        for j in x.juizos.all(): ev.append((j.decidido_em.isoformat(),"inst","Admitiu o recurso" if j.admitido else "Não admitiu o recurso",f"Protocolo {x.protocolo}"))
        for j in x.decisoes.all(): ev.append((j.decidido_em.isoformat(),"inst","Decidiu o recurso",f"Protocolo {x.protocolo}"))
    for x in g["meus_recursos"]: o["recursos"].append(f"{x['objeto']}: {x['situacao_rotulo'].lower()} (protocolo {x['protocolo']}, de {dia(x['interposto_em'])})")
    fechados=[]
    for c in g["resultados_divulgados"]:
        js,_=interpor._janelas_pertinentes(r,c["publicacao"],None,agora)
        if any(agora<=x[1] for x in js): continue
        fechados.append(f"{c['marco']}, {c['natureza_rotulo'].lower()}: "+(f"o prazo terminou em {d(max(x[1] for x in js))}" if js else "o Edital não prevê recurso deste resultado"))
    o["recursos_fechados"]=fechados
    for c in Convocacao.objects.filter(inscricao=r):
        ev.append((c.criado_em.isoformat(),"inst","Convocou a pessoa",f"{c.chamada}ª chamada. Prazo até {d(c.vencimento)}." if c.vencimento else f"{c.chamada}ª chamada."))
        for k in c.desfechos.all(): ev.append(((getattr(k,"registrado_em",None) or k.criado_em).isoformat(),"inst",f"Registrou o resultado da convocação: {k.get_especie_display().lower()}",""))
    for k in ConferenciaDeDocumento.objects.filter(item__inscricao=r).select_related("item"):
        ev.append((k.conferido_em.isoformat(),"inst",{"CONFORME":"Conferiu um documento","PENDENTE":"Devolveu um documento"}.get(k.resultado,"Dispensou um documento"),k.motivo if k.resultado=="PENDENTE" else ""))
    return o
if __name__=="__main__":
    s={}
    for i in CandidateIdentity.objects.filter(subject__in=Inscricao.objects.filter(edital__institution_scope="cefor").values("identity_subject")):
        s[str(i.pk)]=dict(nome=i.nome,inscricoes=[ler(r,i) for r in Inscricao.objects.select_related("edital__processo").filter(identity_subject=i.subject,edital__institution_scope="cefor").order_by("edital__number")])
    json.dump(s,open(sys.argv[1],"w"),ensure_ascii=False); print(len(s))
