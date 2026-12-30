from tests.fixtures.autoridades import *
from processo_seletivo.unidades.models import Unidade
registrar_autoridade(Unidade.objects.get(codigo='cefor'), identificador=AUTORIDADE_DA_SUITE)
from django.utils import timezone
from processo_seletivo.seguranca.application import acessos as a
from processo_seletivo.seguranca.autenticacao import resolver_pessoa
from processo_seletivo.seguranca.domain import Actor
from types import SimpleNamespace as NS
def p(i,n): return resolver_pessoa(NS(provedor='homologacao',identificador=i,nome=n,email=i+'@exemplo.test'))[0]
i=p('ines.duarte','Inês Duarte'); ce=p('celso.viana','Celso Viana')
a.conceder_administracao_institucional(pessoa=i,motivo='Simulação da auditoria.',adicional=False,now=timezone.now())
ator=Actor(i.username,a.ESCOPO_INSTITUCIONAL,frozenset(a.permissoes_dos_papeis([a.ADMINISTRADOR_INSTITUCIONAL])))
x=a.conceder(ator,pessoa=ce,escopo='cefor',papel=a.ADMINISTRADOR_DE_ACESSOS,motivo='Simulação da auditoria.',now=timezone.now())
print('raizes ok')
