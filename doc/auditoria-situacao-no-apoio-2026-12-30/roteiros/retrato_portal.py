"""uso: retrato_portal.py <saída.json> — o HTML do Acompanhar de toda inscrição enviada, e quantas consultas custou."""
import django; django.setup()
import json,sys,re
from django.db import connection
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from unittest import mock
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.identidade.models import CandidateIdentity as I
from processo_seletivo.portal import views
from processo_seletivo.publicacoes.application.selectors import versoes_vigentes
o={}
base=views._inscricao_do_titular
contas={c.subject:c for c in I.objects.all()}
for pk in Inscricao.objects.filter(status="SUBMETIDA").order_by("id").values_list("pk",flat=True):
    def titular(req,_id):
        r=Inscricao.objects.select_related("edital__processo").get(pk=pk); v=versoes_vigentes(edital_ids={r.edital_id})[r.edital_id]; return r,contas[r.identity_subject],v
    from django.contrib.sessions.backends.db import SessionStore
    q=RequestFactory().get("/"); q.session=SessionStore()
    with mock.patch.object(views,"_inscricao_do_titular",titular), CaptureQueriesContext(connection) as c: h=views.acompanhamento(q,pk).content.decode()
    o[str(pk)]=[re.sub(r'(csrfmiddlewaretoken" value=")[^"]*','\\1',h),len(c)]
json.dump(o,open(sys.argv[1],"w")); print(len(o),"páginas;",sum(x[1] for x in o.values()),"consultas")
