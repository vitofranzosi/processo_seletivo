from types import SimpleNamespace as NS
import unicodedata

from django.utils import timezone

from processo_seletivo.seguranca.application import acessos
from processo_seletivo.seguranca.autenticacao import resolver_pessoa
from processo_seletivo.seguranca.domain import Actor


def pessoa(nome):
    partes = nome.lower().split()
    ident = unicodedata.normalize("NFD", f"{partes[0]}.{partes[-1]}").encode("ascii", "ignore").decode()
    p, _ = resolver_pessoa(
        NS(provedor="homologacao", identificador=ident, nome=nome, email=f"{ident}@exemplo.test")
    )
    return p


INST = Actor("implantacao.demo", "institucional", frozenset({"acesso:administrar"}))
ACES = Actor("implantacao.demo", "cefor", frozenset({"acesso:gerir", "acesso:consultar"}))


def papel(p, *papeis, ator=ACES):
    for x in papeis:
        try:
            acessos.conceder(
                ator, pessoa=p, escopo="cefor", papel=x,
                motivo="Ambiente de simulação da auditoria.", now=timezone.now(),
            )
        except Exception as e:
            print("papel", x, e)


dora = pessoa("Dora Almeida")
papel(dora, "administrador-de-acessos", ator=INST)
papel(pessoa("Helena Prado"), "gestor")
papel(pessoa("Paulo Nery"), "publicador")
for nome in ["João da Silva", "Maria Souza", "Pedro Lima", "Ana Costa", "Carlos Braga"]:
    pessoa(nome)
print("ok", [(v.pessoa.first_name, v.papel) for v in acessos.vigentes().select_related("pessoa")])
