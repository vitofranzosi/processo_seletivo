import django; django.setup()
from django.test import Client
from processo_seletivo.interface import identidade
from importlib import import_module
from django.conf import settings
c=Client(HTTP_HOST="localhost"); s=import_module(settings.SESSION_ENGINE).SessionStore(); s.save(); c.cookies[settings.SESSION_COOKIE_NAME]=s.session_key
c.post("/gestao/identificar",{"subject":"serra.apoio","papeis":["apoio"]})
se=c.session
for k,v in list(se.items()):
    if isinstance(v,dict) and v.get("escopo"): v["escopo"]="serra"; se[k]=v
se.save()
A="/gestao/apoio-ao-atendimento/"; import re
from processo_seletivo.identidade.models import CandidateIdentity as I
for t in ["nadia.quintela@exemplo.test","Nádia Quintela","iara.fontes@exemplo.test","iara.fontes","olavo.pi","Otávio Serrano","INS-2026-4CU8VZ8T","F8UE-B75K","beatriz.duas@exemplo.test","treino.formalizacao","31415926590"]:
    c.post(A,{"termo":t}); h=c.get(A).content.decode(); print(t,"->",len(set(re.findall(rf'href="({A}(?:pess|end|cod|equ)[^"]+)"',h))), re.findall(r'inscricoes-de-quem-se-achou">([^<]*)',h))
n=I.objects.get(nome__startswith="Nádia Q"); print("direto Nádia",c.get(f"{A}pessoas/{n.pk}").status_code,"código F8UE",c.get(A+"codigos/F8UE-B75K").status_code)
