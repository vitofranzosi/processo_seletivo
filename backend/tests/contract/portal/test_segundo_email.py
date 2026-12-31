"""Não perder o acesso, e saber o que fazer (237, US1; FR-13900 a FR-13902)."""

import re

import pytest
from django.core import mail
from django.test import Client
from django.urls import reverse

from processo_seletivo.identidade.application import associacao
from processo_seletivo.identidade.models import DesafioDeAcesso
from tests.fixtures.autoridades import declarar_canal
from tests.fixtures.candidato import JOAO, MARIA, identificar
from tests.fixtures.recuperacao import conta_com_inscricao

pytestmark = [pytest.mark.django_db, pytest.mark.contract]

CONVITE = "Cadastrar um segundo e-mail"
LISTA = reverse("portal:inscricoes")


@pytest.fixture(autouse=True)
def contato(db):
    declarar_canal("contato@exemplo.test")


def test_o_convite_a_quem_enviou_e_entra_por_um_so(client, selecao):
    conta, inscricao = conta_com_inscricao(selecao)
    identificar(client, MARIA)
    for pagina in (LISTA, reverse("portal:comprovante", args=[inscricao.pk])):
        corpo = re.sub(r"\s+", " ", client.get(pagina).content.decode())
        assert CONVITE in corpo and reverse("portal:conta") in corpo
        assert "do trabalho ou da escola pode deixar de existir" in corpo
        assert "É opcional" in corpo and "os avisos continuam indo ao principal" in corpo

    associacao.associar_credencial(conta, "segundo@exemplo.test", "segundo@exemplo.test")
    for pagina in (LISTA, reverse("portal:comprovante", args=[inscricao.pk])):
        assert CONVITE not in client.get(pagina).content.decode()


def test_quem_nao_enviou_nao_e_convidado(client, inscricao_de_maria):
    identificar(client, MARIA)
    corpo = client.get(LISTA).content.decode()
    assert inscricao_de_maria.status == "RASCUNHO"
    assert CONVITE not in corpo


def test_a_lista_vazia_pergunta_pelo_outro_email(client):
    identificar(client, JOAO)
    corpo = client.get(LISTA).content.decode()
    assert "Já se inscreveu com outro e-mail?" in corpo
    assert "contato@exemplo.test" in corpo


def test_a_tela_do_codigo_orienta_igual_com_e_sem_conta(selecao):
    """Dita só a quem tem conta, a orientação contaria quem é candidato (FR-021 da `010`)."""
    conta_com_inscricao(selecao)
    telas = []
    for email in (MARIA.email, "ninguem@exemplo.test"):
        DesafioDeAcesso.objects.all().delete()
        mail.outbox.clear()
        visitante = Client()
        visitante.post(reverse("portal:acesso"), {"email": email})
        corpo = visitante.get(reverse("portal:acesso-codigo")).content.decode()
        assert "Não abre mais este e-mail?" in corpo and "contato@exemplo.test" in corpo
        corpo = re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", corpo)
        telas.append(corpo.replace(email, "X"))
    assert telas[0] == telas[1]
