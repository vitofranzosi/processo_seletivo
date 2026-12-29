"""Tempo e consultas em escala: 40 mil inscritos, 200 mil pedidos de código, 100 mil tentativas, 400 mil eventos."""
import django, time
django.setup()
from django.test import Client
from django.db import connection, reset_queries
from django.conf import settings
settings.DEBUG=True
A="/gestao/apoio-ao-atendimento/"
def cli():
    c=Client(HTTP_HOST="localhost"); c.post("/gestao/identificar",{"subject":"escala","papeis":["apoio"]}); return c
c=cli()
import re
def mede(n,f):
    for k in range(2): reset_queries(); t=time.time(); r=f(); d=time.time()-t
    q=connection.queries; print(f"{n:<42} {r.status_code} {d*1000:7.0f} ms  {len(q):3} consultas; pior {max(float(x['time']) for x in q)*1000:.0f} ms"); return r
def p(t):
    c.post(A,{"termo":t}); return c.get(A)
from processo_seletivo.identidade.models import CandidateIdentity as I
for t in ["Silva","p7777@escala.test","nunca77","zzzzzz","INS-2026-XXXX1234","10000000777","escala.test"]: mede("procura: "+t,lambda:p(t))
mede("pessoa (1 inscrição)",lambda:c.get(f"{A}pessoas/{I.objects.get(subject='cand:esc777').pk}"))
v=I.objects.get(nome__startswith="Valentina Escala").pk
mede("pessoa (12 inscrições, 80 msgs, 560 reg.)",lambda:c.get(f"{A}pessoas/{v}")); mede("idem, todos",lambda:c.get(f"{A}pessoas/{v}?todos=1"))
from django.core.management import call_command
