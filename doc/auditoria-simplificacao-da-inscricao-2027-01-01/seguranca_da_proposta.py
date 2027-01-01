"""O que a proposta precisa continuar recusando, com `proposta.patch` aplicado (não é teste da suíte)."""

import re
import uuid

import pytest
from django.core import mail
from django.test import Client
from django.urls import reverse

from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.jornada_de_inscricao import DOC, TEC, Pessoa, relogio_que_anda

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def relogio(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    with relogio_que_anda() as andando:
        yield andando


@pytest.fixture
def antiga(relogio, selecao):
    """Cadastro completo, noutro aparelho, sem sessão."""
    pessoa = Pessoa(selecao).entrar().completar_dados()
    relogio.andar(minutes=5)
    return pessoa.outro_aparelho()


def rota(edital, perfil=DOC):
    return reverse("portal:inscrever", args=[edital.id, perfil])


def confirmar(pessoa, **mais):
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    return pessoa.client.post(reverse("portal:acesso-codigo"), {"codigo": codigo, **mais})


def test_o_botao_abre_uma_inscricao_so(antiga, selecao):
    antiga.clicar().pedir_codigo()
    tela = antiga.client.get(reverse("portal:acesso-codigo")).content.decode()
    assert "Confirmar código e continuar a inscrição" in tela and not Inscricao.objects.exists()
    resposta = confirmar(antiga, vaga=rota(selecao), abrir="1")
    assert resposta.url == reverse("portal:inscricao", args=[Inscricao.objects.get().pk])


def test_o_endereco_compartilhado_so_leva_ate_a_tela(antiga, selecao):
    antiga.client.get(f"{reverse('portal:acesso')}?destino={rota(selecao)}")
    antiga.pedir_codigo()
    antiga.client.get(f"{reverse('portal:acesso-codigo')}?destino={rota(selecao)}&abrir=1")
    assert not Inscricao.objects.exists()


def test_codigo_errado_nao_abre(antiga, selecao):
    antiga.clicar().pedir_codigo()
    url = reverse("portal:acesso-codigo")
    antiga.client.post(url, {"codigo": "000000", "vaga": rota(selecao), "abrir": "1"})
    assert not Inscricao.objects.exists()


def test_sem_o_campo_do_botao_volta_a_vaga(antiga, selecao):
    antiga.clicar().pedir_codigo()
    assert "#vaga-" in confirmar(antiga).url and not Inscricao.objects.exists()


@pytest.mark.parametrize("falsa", ["https://fora.test/x", "/conta", ""])
def test_a_vaga_forjada_nao_abre(antiga, selecao, falsa):
    antiga.clicar().pedir_codigo()
    resposta = confirmar(antiga, vaga=falsa, abrir="1")
    assert resposta.url.startswith("/") and not Inscricao.objects.exists()


def test_a_vaga_que_nao_existe_nao_abre(antiga, selecao):
    antiga.clicar().pedir_codigo()
    resposta = confirmar(antiga, vaga=rota(selecao, uuid.uuid4()), abrir="1")
    assert resposta.status_code == 302 and not Inscricao.objects.exists()


def test_duas_abas_cada_botao_abre_a_vaga_que_nomeou(antiga, selecao):
    antiga.clicar(DOC).pedir_codigo().clicar(TEC)
    confirmar(antiga, vaga=rota(selecao, DOC), abrir="1")
    assert str(Inscricao.objects.get().profile_id) == DOC


def test_a_tela_e_a_mesma_para_quem_tem_e_para_quem_nao_tem_conta(antiga, selecao):
    def texto(pessoa):
        pessoa.clicar().pedir_codigo()
        html = pessoa.client.get(reverse("portal:acesso-codigo")).content.decode()
        html = re.sub(r'value="[^"]*"', "", html).replace(pessoa.email, "·")
        return re.sub(r"csrf\S+|daqui a \d+", "", html)

    assert texto(antiga) == texto(Pessoa(selecao))


def test_quem_nao_tem_cadastro_vai_aos_dados_e_nada_se_abre(relogio, selecao):
    nova = Pessoa(selecao).clicar().pedir_codigo()
    assert confirmar(nova, vaga=rota(selecao), abrir="1").url == reverse("portal:meus-dados")
    assert not Inscricao.objects.exists()


def test_sem_o_token_o_formulario_de_outro_site_nao_entra(antiga, selecao):
    estrito = Client(enforce_csrf_checks=True)
    resposta = estrito.post(reverse("portal:acesso-codigo"), {"codigo": "123456", "abrir": "1"})
    assert resposta.status_code == 403
