"""O e-mail que saiu da conta não a abre mais, por caminho nenhum (237, FR-13910, SC-7302).

Antes, removido o e-mail, quem ficasse com a caixa provava o código, recebia o convite de
participação anterior — a inscrição guarda o endereço — e, com o CPF, entrava.
"""

import pytest
from django.test import Client
from django.urls import reverse

from processo_seletivo.identidade.application import associacao, credenciais
from processo_seletivo.identidade.models import CandidateIdentity, DesafioDeAcesso
from tests.fixtures.recuperacao import (
    CPF,
    NOVO,
    PERDIDO,
    confirmar_cpf,
    conta_com_inscricao,
    dentro,
    enderecos,
    provar,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def trocou(selecao):
    """Quem trocou de e-mail por conta própria e removeu o antigo."""
    conta, inscricao = conta_com_inscricao(selecao)
    nova = associacao.associar_credencial(conta, NOVO, NOVO)
    credenciais.tornar_principal(conta, nova.pk)
    antiga = conta.credenciais.get(email_canonico=PERDIDO)
    assert credenciais.remover(conta, antiga.pk) == credenciais.REMOVIDA
    return conta, inscricao


def test_quem_ficou_com_a_caixa_ganha_a_propria_conta(trocou):
    conta, _ = trocou
    dele = Client()
    assert provar(dele, PERDIDO)["Location"] == reverse("portal:inscricoes")
    assert dentro(dele) != str(conta.pk)
    # O convite não está lá nem para quem conhece o endereço dele, com o CPF certo.
    confirmar_cpf(dele)
    assert dentro(dele) != str(conta.pk)
    assert enderecos(conta) == [(NOVO, True)]


def test_nem_pela_retomada(trocou):
    conta, _ = trocou
    dele = Client()
    provar(dele, PERDIDO)
    lista = dele.get(reverse("portal:inscricoes")).content.decode()
    assert "Já participou antes?" not in lista
    assert dele.post(reverse("portal:acesso-retomar")).status_code == 404
    assert enderecos(conta) == [(NOVO, True)]


def test_um_convite_aberto_antes_nao_serve_depois(selecao):
    """O alvo anotado no convite não basta: a regra se relê na confirmação."""
    conta, _ = conta_com_inscricao(selecao)
    conta.credenciais.all().delete()
    dele = Client()
    assert provar(dele, PERDIDO)["Location"] == reverse("portal:acesso-reconciliar")
    associacao.associar_credencial(conta, NOVO, NOVO)
    resposta = confirmar_cpf(dele)
    assert resposta.status_code == 200
    assert "Não foi possível confirmar" in resposta.content.decode()
    assert enderecos(conta) == [(NOVO, True)]


def test_a_conta_sem_email_provado_continua_alcancada(selecao):
    conta, _ = conta_com_inscricao(selecao)
    conta.credenciais.all().delete()
    dela = Client()
    provar(dela, PERDIDO)
    confirmar_cpf(dela)
    assert dentro(dela) == str(conta.pk)
    assert enderecos(conta) == [(PERDIDO, True)]


def test_e_pela_retomada_tambem(selecao):
    conta, _ = conta_com_inscricao(selecao)
    conta.credenciais.all().delete()
    dela = Client()
    provar(dela, PERDIDO)
    dela.post(reverse("portal:acesso-reconciliar"), {"acao": "continuar"})
    assert dentro(dela) != str(conta.pk)
    DesafioDeAcesso.objects.all().delete()
    dela.post(reverse("portal:acesso-retomar"))
    from tests.fixtures.recuperacao import codigo_da_caixa

    dela.post(reverse("portal:acesso-codigo"), {"codigo": codigo_da_caixa(PERDIDO)})
    confirmar_cpf(dela)
    assert dentro(dela) == str(conta.pk)
    assert CandidateIdentity.objects.filter(cpf_normalizado=CPF).count() == 1
