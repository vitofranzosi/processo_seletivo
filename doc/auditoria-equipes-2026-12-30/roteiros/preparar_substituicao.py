import json
from django.utils import timezone
from django.contrib.auth import get_user_model
from processo_seletivo.seguranca.application import acessos as a
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.interface.identidade import PAPEIS
from processo_seletivo.comissoes.models import *
from processo_seletivo.comissoes.application.alocacao import alocar
from processo_seletivo.comissoes.domain.etapas import etapas_vigentes
from processo_seletivo.avaliacoes.application.distribuicao import distribuir
from processo_seletivo.avaliacoes.application.avaliacao import concluir
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.processos.models import Edital
from processo_seletivo.inscricoes.models import Inscricao
from decimal import Decimal
ids=json.load(open("/tmp/auditoria-equipes/ids.json"))
A=Actor("implantacao.demo","cefor",frozenset({"acesso:gerir","acesso:consultar"}))
U=get_user_model()
for nome,sub in ids["pessoas"].items():
    p=U.objects.get(username=sub)
    if not a.papeis_vigentes(p.id,"cefor"): a.conceder(A,pessoa=p,escopo="cefor",papel="integrante",motivo="Integra comissão (simulação).",now=timezone.now())
G=Actor(U.objects.get(first_name="Helena Prado").username,"cefor",frozenset(PAPEIS["gestor"][1]))
pid,eid=ids["simples"]; ed=Edital.objects.get(pk=eid)
prova=[k for k,v in etapas_vigentes(ed).items() if v["name"]=="Prova objetiva"][0]
def membro(nome): return MembroComissao.objects.get(processo_id=pid,identity_subject=ids["pessoas"][nome],ativo=True)
rui=membro("Rui Tavares")
alocar(actor=G,processo_id=pid,membro_id=rui.id,edital_id=eid,etapa_id=prova,idempotency_key="sim-alocar-rui-0001",correlation_id="sim")
ins=list(Inscricao.objects.filter(edital=ed,status="SUBMETIDA").order_by("protocolo"))
r=distribuir(actor=G,processo_id=pid,edital_id=eid,etapa_id=prova,membro_ids=[rui.id],inscricao_ids=[i.id for i in ins],idempotency_key="sim-distribuir-rui-01",correlation_id="sim")
v=effective_version(edital_id=eid)
for i in ins[:2]:
    concluir(ator=Actor(rui.identity_subject,"cefor",frozenset()),edital=ed,etapa_id=prova,inscricao_id=i.id,pontuacao=Decimal("8"),parecer="Simulação.",expected_revision=1,versao_reconhecida=v.id,correlation_id="sim")
for m in MembroComissao.objects.filter(processo_id=pid,ativo=True): print(m.display_label or "(sem rótulo)",m.identity_subject[:14],[x.etapa_id==prova for x in m.alocacoes.filter(ativo=True)])
print("ok",len(ins))
