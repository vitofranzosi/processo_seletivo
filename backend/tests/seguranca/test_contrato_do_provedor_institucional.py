from django.test import override_settings

from processo_seletivo.seguranca.autenticacao import (
    modo_do_provedor,
    provedor_configurado,
)
from processo_seletivo.seguranca.provedores.ldap_ifes import (
    CategoriaLDAP,
    ProvedorLDAPIfes,
)
from tests.fixtures.provedor_simulado import ProvedorSimulado


def test_modos_dos_dois_contratos_sao_distintos():
    assert modo_do_provedor(ProvedorLDAPIfes()) == "credenciais"
    assert modo_do_provedor(ProvedorSimulado()) == "redirecionamento"


def test_categorias_de_resultado_sao_fechadas():
    assert {categoria.value for categoria in CategoriaLDAP} == {
        "autenticada",
        "recusada",
        "indisponivel",
        "confianca_recusada",
        "configuracao_recusada",
    }


def test_provedor_desconhecido_e_recusado_sem_expor_import_error():
    with override_settings(
        GESTAO_PROVEDOR_INSTITUCIONAL="processo_seletivo.seguranca.nao_existe.Provedor"
    ):
        assert provedor_configurado() is None
