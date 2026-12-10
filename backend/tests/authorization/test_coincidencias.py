from uuid import UUID

import pytest
from django.utils import timezone

from processo_seletivo.coincidencias.domain.autorizacao import (
    pode_analisar,
    pode_decidir,
    pode_revisar,
)
from processo_seletivo.comissoes.models import AlocacaoAConferencia
from tests.conftest import ator_institucional

pytestmark = [pytest.mark.django_db, pytest.mark.authorization]

PERFIL_A = UUID("00000000-0000-4000-8000-000000018001")
PERFIL_B = UUID("00000000-0000-4000-8000-000000018002")


def _alocar(membro, edital, perfil):
    return AlocacaoAConferencia.objects.create(
        membro=membro,
        edital=edital,
        perfil_id=perfil,
        criado_em=timezone.now(),
        criado_por="preparacao",
        unidade_de_atuacao=edital.institution_scope,
    )


def test_gestor_analisa_decide_e_revisa_todos_os_perfis(gestor, edital_a):
    assert pode_analisar(gestor, edital_a, {PERFIL_A, PERFIL_B}) is not None
    assert pode_decidir(gestor, edital_a) is not None
    assert pode_revisar(gestor, edital_a) is not None


def test_presidencia_tem_as_tres_capacidades(edital_a, comissao_de_a):
    presidente = ator_institucional("maria")

    assert pode_analisar(presidente, edital_a, {PERFIL_A, PERFIL_B}) is not None
    assert pode_decidir(presidente, edital_a) is not None
    assert pode_revisar(presidente, edital_a) is not None


def test_membro_precisa_cobrir_todos_os_perfis_para_analisar(edital_a, comissao_de_a):
    membro = comissao_de_a["joao"]
    ator = ator_institucional("joao")
    _alocar(membro, edital_a, PERFIL_A)

    assert pode_analisar(ator, edital_a, {PERFIL_A}) is not None
    assert pode_analisar(ator, edital_a, {PERFIL_A, PERFIL_B}) is None

    _alocar(membro, edital_a, PERFIL_B)

    assert pode_analisar(ator, edital_a, {PERFIL_A, PERFIL_B}) is not None


def test_alocacao_para_todos_os_perfis_autoriza_analise(edital_a, comissao_de_a):
    membro = comissao_de_a["joao"]
    ator = ator_institucional("joao")
    _alocar(membro, edital_a, None)

    assert pode_analisar(ator, edital_a, {PERFIL_A, PERFIL_B}) is not None


def test_membro_alocado_nao_decide_nem_revisa(edital_a, comissao_de_a):
    membro = comissao_de_a["joao"]
    ator = ator_institucional("joao")
    _alocar(membro, edital_a, None)

    assert pode_decidir(ator, edital_a) is None
    assert pode_revisar(ator, edital_a) is None


def test_escopo_alheio_nao_obtem_capacidade(edital_a):
    ator = ator_institucional("maria", "comissao:gerir", escopo="outra-unidade")

    assert pode_analisar(ator, edital_a, {PERFIL_A}) is None
    assert pode_decidir(ator, edital_a) is None
    assert pode_revisar(ator, edital_a) is None
