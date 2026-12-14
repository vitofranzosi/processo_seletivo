"""Provedor de credenciais controlado da 184; nunca importado por produção."""

from processo_seletivo.seguranca.provedores.ldap_ifes import CategoriaLDAP, ResultadoLDAP

CAMINHO = "tests.fixtures.provedor_ldap.ProvedorLDAPControlado"


class ProvedorLDAPControlado:
    nome = "ifes-ad"
    modo = "credenciais"
    apenas_para_testes = True
    resultado = ResultadoLDAP(CategoriaLDAP.RECUSADA)
    chamadas = []

    @classmethod
    def limpar(cls):
        cls.resultado = ResultadoLDAP(CategoriaLDAP.RECUSADA)
        cls.chamadas = []

    def autenticar(self, *, login, senha):
        self.__class__.chamadas.append((login, senha))
        return self.__class__.resultado
