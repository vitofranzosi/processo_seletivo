"""A titular volta à conta pelo e-mail aprovado (237, US3; FR-13930 a FR-13932, SC-7301)."""

import pytest
from django.forms.models import model_to_dict
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.identidade.application import associacao, recuperacao
from processo_seletivo.identidade.models import (
    VALIDADE_DA_APROVACAO,
    CandidateIdentity,
    RecuperacaoDeAcesso,
)
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.recuperacao import (
    LUCIA,
    NOVO,
    PAULO,
    PERDIDO,
    aprovada,
    codigo_da_caixa,
    confirmar_cpf,
    conta_com_inscricao,
    dentro,
    enderecos,
    inscricao_enviada,
    pedir,
    provar,
)

pytestmark = [pytest.mark.django_db, pytest.mark.acceptance]

CONVITE = reverse("portal:acesso-reconciliar")
LISTA = reverse("portal:inscricoes")


@pytest.fixture
def cena(selecao):
    return conta_com_inscricao(selecao)


def retrato(inscricao):
    inscricao.refresh_from_db()
    return model_to_dict(inscricao)


def test_ana_volta_e_so_o_email_novo_abre_a_conta(cena):
    conta, inscricao = cena
    celular, ana = Client(), Client()
    provar(celular, PERDIDO)
    antes = retrato(inscricao)
    aprovada(conta)
    # Aprovado não muda nada: o antigo continua abrindo.
    assert dentro(celular) == str(conta.pk)

    assert provar(ana, NOVO)["Location"] == CONVITE
    tela = ana.get(CONVITE).content.decode()
    assert "A instituição aprovou este e-mail para uma conta que já existe" in tela
    assert confirmar_cpf(ana)["Location"] == LISTA

    assert dentro(ana) == str(conta.pk)
    assert enderecos(conta) == [(NOVO, True)]
    assert dentro(celular) is None
    assert retrato(inscricao) == antes
    assert inscricao.email == PERDIDO

    # E a caixa perdida não volta, mesmo com o CPF.
    colega = Client()
    assert provar(colega, PERDIDO)["Location"] == LISTA
    assert dentro(colega) != str(conta.pk)


@pytest.mark.parametrize("falta", ["pedido", "aprovacao"])
def test_sem_pedido_ou_sem_aprovacao_ela_ganha_uma_conta_vazia(cena, falta):
    conta, _ = cena
    if falta == "aprovacao":
        pedir(conta)
    ana = Client()
    assert provar(ana, NOVO)["Location"] == LISTA
    assert dentro(ana) != str(conta.pk)


def test_cpf_errado_nao_entra_nem_gasta_a_aprovacao(cena):
    conta, _ = cena
    aprovada(conta)
    ana = Client()
    provar(ana, NOVO)
    for _ in range(5):
        confirmar_cpf(ana, "111.444.777-35")
    assert dentro(ana) != str(conta.pk)
    assert enderecos(conta) == [(PERDIDO, True)]
    # Ficou com uma conta vazia; a retomada a leva à certa.
    _retomar(ana)
    confirmar_cpf(ana)
    assert dentro(ana) == str(conta.pk)


def _retomar(client):
    assert "Já participou antes?" in client.get(LISTA).content.decode()
    from processo_seletivo.identidade.models import DesafioDeAcesso

    DesafioDeAcesso.objects.all().delete()
    client.post(reverse("portal:acesso-retomar"))
    return client.post(reverse("portal:acesso-codigo"), {"codigo": codigo_da_caixa(NOVO)})


def test_quem_ja_tinha_uma_conta_vazia_fica_com_uma_so(cena):
    """E o segundo e-mail da vazia, que ninguém aprovou, não passa — nem vira o principal."""
    conta, _ = cena
    ana = Client()
    provar(ana, "mais.antigo@exemplo.test")
    vazia = CandidateIdentity.objects.get(pk=dentro(ana))
    associacao.associar_credencial(vazia, NOVO, NOVO)
    aprovada(conta)
    assert _retomar(ana)["Location"] == CONVITE
    confirmar_cpf(ana)
    assert dentro(ana) == str(conta.pk)
    assert enderecos(conta) == [(NOVO, True)]
    assert not CandidateIdentity.objects.filter(pk=vazia.pk).exists()


def test_entrando_direto_na_conta_vazia_o_convite_aparece(cena):
    conta, _ = cena
    associacao.criar_identidade_com(NOVO, NOVO)
    aprovada(conta)
    ana = Client()
    provar(ana, NOVO)
    assert "Já participou antes?" in ana.get(LISTA).content.decode()


def test_recusar_o_convite_nao_gasta_a_aprovacao(cena):
    conta, _ = cena
    aprovada(conta)
    ana = Client()
    provar(ana, NOVO)
    ana.post(CONVITE, {"acao": "continuar"})
    assert dentro(ana) != str(conta.pk)
    _retomar(ana)
    confirmar_cpf(ana)
    assert dentro(ana) == str(conta.pk)


# --- O convite aberto, e a aprovação que deixou de valer ---


def _encerrar(feito):
    recuperacao.encerrar(LUCIA, feito.pk, motivo="A titular não pediu.")


def _vencer(feito):
    antes = timezone.now() - VALIDADE_DA_APROVACAO
    RecuperacaoDeAcesso.objects.filter(pk=feito.pk).update(aprovado_em=antes)


def _refazer_para_outro(feito):
    _encerrar(feito)
    outro = pedir(feito.conta, email="certo@exemplo.test")
    recuperacao.aprovar(PAULO, outro.pk)


@pytest.mark.parametrize("muda", [_encerrar, _vencer, _refazer_para_outro])
def test_o_convite_aberto_nao_sobrevive_a_aprovacao(cena, muda):
    conta, _ = cena
    feito = aprovada(conta)
    ana = Client()
    provar(ana, NOVO)
    muda(feito)
    assert confirmar_cpf(ana).status_code == 200
    assert enderecos(conta) == [(PERDIDO, True)]
    assert dentro(ana) != str(conta.pk)


def test_encerrada_entre_o_cpf_e_a_gravacao_nada_muda(cena, monkeypatch):
    """A janela de milissegundos: o CPF conferiu, e a aprovação caiu antes da trava."""
    conta, _ = cena
    feito = aprovada(conta)
    ana = Client()
    provar(ana, NOVO)
    original = associacao.confirmar_cpf

    def confere_e_encerra(desafio, cpf):
        achada = original(desafio, cpf)
        _encerrar(feito)
        return achada

    monkeypatch.setattr(associacao, "confirmar_cpf", confere_e_encerra)
    corpo = confirmar_cpf(ana).content.decode()
    assert "Não foi possível concluir" in corpo
    assert enderecos(conta) == [(PERDIDO, True)]


def test_o_email_que_ganhou_inscricao_no_meio_nao_junta_as_contas(cena, selecao):
    conta, _ = cena
    dela = associacao.criar_identidade_com(NOVO, NOVO)
    aprovada(conta)
    ana = Client()
    provar(ana, NOVO)
    _retomar(ana)
    inscricao_enviada(selecao, subject=dela.subject, email=NOVO)
    corpo = confirmar_cpf(ana).content.decode()
    assert "Não foi possível concluir" in corpo
    assert enderecos(conta) == [(PERDIDO, True)] and enderecos(dela) == [(NOVO, True)]
    assert Inscricao.objects.filter(identity_subject=dela.subject).exists()


def test_o_convite_largado_noutro_computador_nao_entra_depois(cena):
    """A prova é de antes da efetivação: a sessão que nasce dela já vem encerrada (D-003)."""
    conta, _ = cena
    aprovada(conta)
    lan_house, em_casa = Client(), Client()
    provar(lan_house, NOVO)
    provar(em_casa, NOVO)
    # As duas provas valem; quem conclui é a de casa.
    confirmar_cpf(em_casa)
    assert dentro(em_casa) == str(conta.pk)
    lan_house.post(CONVITE, {"acao": "continuar"})
    assert dentro(lan_house) is None


def test_a_caixa_antiga_volta_a_abrir_antes_da_entrada(cena):
    conta, _ = cena
    aprovada(conta)
    ana = Client()
    provar(ana, PERDIDO)
    assert dentro(ana) == str(conta.pk)


def test_o_email_novo_digitado_errado_nao_abre_sem_o_cpf(cena):
    conta, _ = cena
    aprovada(conta, email="estranho@exemplo.test")
    estranho = Client()
    provar(estranho, "estranho@exemplo.test")
    confirmar_cpf(estranho, "987.654.321-00")
    assert dentro(estranho) != str(conta.pk)
    assert enderecos(conta) == [(PERDIDO, True)]


def test_a_inscricao_antiga_de_outra_pessoa_nao_desvia(cena, selecao):
    """Vale a conta aprovada, ainda que o endereço conste da inscrição de alguém sem login."""
    conta, _ = cena
    outra = CandidateIdentity.objects.create(
        subject="cand:de-antes",
        nome_civil="Outra",
        cpf_normalizado="98765432100",
        created_at=timezone.now(),
    )
    inscricao_enviada(selecao, subject=outra.subject, email=NOVO)
    aprovada(conta)
    ana = Client()
    provar(ana, NOVO)
    confirmar_cpf(ana)
    assert dentro(ana) == str(conta.pk)
