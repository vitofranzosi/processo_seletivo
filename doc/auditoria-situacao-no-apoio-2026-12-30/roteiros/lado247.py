"""Em toda inscrição enviada da base: o texto do bloco no portal e no Apoio, e o que o cartão diz."""
import django; django.setup()
import re,html,json,sys
from collections import Counter
from django.template.loader import render_to_string
from django.utils import timezone
from processo_seletivo.apoio.application import cartao,possibilidades,resposta
from processo_seletivo.apoio.domain import exposicao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal import views
from processo_seletivo.publicacoes.application.selectors import versoes_vigentes
from processo_seletivo.shared.leitura_unica import leitura_unica
t=lambda h: " ".join(html.unescape(re.sub(r"<[^>]+>"," ",re.sub(r"<svg.*?</svg>"," ",h,flags=re.S))).split())
agora=timezone.now(); dif=0; c=Counter(); casos=[]; vaz=0
for r in Inscricao.objects.select_related("edital__processo").order_by("edital__number","email"):
    with leitura_unica():
        v=versoes_vigentes(edital_ids=[r.edital_id]); s=possibilidades.ler([r],agora=agora); (k,)=cartao.ler(s,v,agora=agora); assert not k.falhou,r.pk
        n=exposicao.nomes_reservados(v[r.edital_id].content)
        tudo=" ".join([t(k.bloco),*(a+" "+b for a,b in (*k.pendencias,*k.informacoes,*k.dados)),*(d.nome+d.motivo for d in k.documentos),resposta.da_inscricao(k)])
        for nome in n:
            if re.search(rf"(?<!\w){re.escape(nome)}(?!\w)",tudo,re.I): vaz+=1; print("VAZA",r.edital.number,nome)
        cod=k.lida["situacao"].codigo if k.lida else r.status
        if k.bloco:
            l=views.ler_a_situacao(r,v[r.edital_id],agora=agora); p=render_to_string("portal/_situacao_da_inscricao.html",l); nn=n|{x["lista"]:exposicao.LISTA for x in l["resultados_divulgados"] if x["lista_id"]}
            if exposicao.sem_os_nomes(t(p),nn)!=t(k.bloco): dif+=1; print("DIF",r.edital.number,r.email)
    c[(cod,k.natureza.rotulo if k.natureza else "—")]+=1
    casos.append((r.edital.number,r.email,cod,k.natureza.rotulo,str(k.prazo),[(d.nome,d.estado) for d in k.documentos],k.pendencias,k.informacoes,k.atencao,resposta.da_inscricao(k)))
print(len(casos),"inscrições; textos diferentes:",dif,"; nomes de lista à vista:",vaz)
for a,b in sorted(c.items()): print(b,*a,sep=" | ")
json.dump(casos,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
