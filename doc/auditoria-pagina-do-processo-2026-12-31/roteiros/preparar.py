import os, sys, json, django
sys.path[:0]=[os.getcwd(), os.path.dirname(os.path.abspath(__file__))]
django.setup()
from django.conf import settings; settings.ALLOWED_HOSTS=["*"]
from django.test import Client
from django.utils import timezone
from datetime import timedelta
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.unidades.models import Unidade
from processo_seletivo.seguranca.models import Vinculo
from tests.seguranca.apoio import pessoa, vincular, entrar, no_processo
from tests.fixtures.autoridades import registrar_unidade
if not Unidade.objects.filter(codigo="serra").exists():
    registrar_unidade("serra", nome="Campus Serra", sigla="Serra")
G={"helena":"Helena Prado","gil":"Gil Torres","rita":"Rita Campos","ana":"Ana Paula da Silva","carlos":"Carlos Braga","lia":"Lia Moura","dora":"Dora Almeida","hugo":"Hugo Nunes"}
P={k:pessoa(k,nome=n,email=f"{k}@exemplo.test") for k,n in G.items()}
def v(q,esc,papel):
    if not Vinculo.objects.filter(pessoa=P[q],escopo=esc,papel=papel).exists(): vincular(P[q],esc,papel)
v("helena","cefor","gestor");v("dora","cefor","administrador-de-acessos");v("ana","cefor","elaborador");v("hugo","cefor","homologador");v("carlos","cefor","publicador")
v("gil","serra","gestor");v("rita","serra","administrador-de-acessos")
if not Unidade.objects.filter(codigo="vitoria").exists(): registrar_unidade("vitoria", nome="Campus Vitória", sigla="Vitória")
v("lia","vitoria","gestor");v("lia","vitoria","administrador-de-acessos")
def proc(esc,cod,num,tit,pst,est):
    p=ProcessoSeletivo.objects.filter(institutional_code=cod,institution_scope=esc).first()
    if p: return p
    a=timezone.now()
    p=ProcessoSeletivo.objects.create(institution_scope=esc,institutional_code=cod,title=tit,status=pst,created_at=a,created_by="fixture",last_changed_at=a)
    Edital.objects.create(processo=p,institution_scope=esc,number=num,year=2026,title=tit,status=est,created_at=a,created_by="fixture")
    return p
ids={
 "novo-acumula":proc("vitoria","PS-2027-062","62","Tutores a distância","EM_ELABORACAO","EM_ELABORACAO"),
 "novo-campus":proc("serra","PS-2027-062","62","Tutores a distância","EM_ELABORACAO","EM_ELABORACAO"),
 "novo-cefor":proc("cefor","PS-2027-062","96","Tutores a distância","EM_ELABORACAO","EM_ELABORACAO"),
 "revisao":proc("cefor","PS-2027-063","97","Professor formador UAB","EM_ELABORACAO","EM_REVISAO"),
 "homologado":proc("cefor","PS-2027-064","98","Pós em Educação Inclusiva","EM_ELABORACAO","HOMOLOGADO"),
 "revisao-campus":proc("serra","PS-2027-063","63","Professor formador UAB","EM_ELABORACAO","EM_REVISAO"),
}
for cod in ("PS-UAB-2026","PS-EAD-2026-2","PS-DEMO-2026","PS-ENCERRADO-2025","PS-CANCELADO-2026",*[f"SIM-TREINAMENTO-{n:03d}" for n in range(1,16)]):
    ids[cod]=ProcessoSeletivo.objects.get(institutional_code=cod)
cookies={}
for q in G:
    c=Client(); entrar(c,q,nome=G[q],email=f"{q}@exemplo.test"); cookies[q]=c.cookies["sessionid"].value if "sessionid" in c.cookies else ""
json.dump({"ids":{k:str(p.pk) for k,p in ids.items()},"cookies":cookies},open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"alvos.json"),"w"),indent=1)
print(cookies)
