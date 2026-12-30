# O acesso a unidade das nove pessoas da comissao (hoje, sem ele, a designada para em "sem acesso").
from django.contrib.auth import get_user_model
from django.utils import timezone
from processo_seletivo.comissoes.models import MembroComissao
from processo_seletivo.seguranca.application import acessos
from processo_seletivo.seguranca.domain import Actor
print({k: v[0] for k, v in acessos.catalogo().items()})
ACES = Actor("implantacao.demo", "cefor", frozenset({"acesso:gerir", "acesso:consultar"}))
for m in MembroComissao.objects.filter(ativo=True):
    p = get_user_model().objects.get(username=m.identity_subject)
    acessos.conceder(ACES, pessoa=p, escopo="cefor", papel="integrante", motivo="Simulação do estudo.", now=timezone.now())
print("acessos ok")
