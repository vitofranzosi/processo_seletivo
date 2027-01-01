"""O portal não oferece o que o comando recusa (varredura de 30/12/2026).

Cada caso confere os dois lados: o que a tela diz e o que o sistema responde a quem age.
"""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.application import cancelamento
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.cancelamento import cancelar, enviar, preencher
from tests.fixtures.candidato import MARIA, identificar
from tests.fixtures.publicacao import encerrar_inscricoes
from tests.fixtures.suspensao import suspender

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def sessao(client, inscricao_de_maria):
    identificar(client, MARIA)
    return client


def corpo(client, nome, *args):
    pagina = client.get(reverse(f"portal:{nome}", args=args)).content.decode()
    return " ".join(pagina.split("<main", 1)[1].split())


def terminar(api_client, selecao):
    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(hours=1))


def test_suspensas_o_acompanhamento_leva_a_cancelar_enquanto_se_pode(
    sessao, inscricao_de_maria, selecao
):
    enviada = enviar(inscricao_de_maria)
    suspender(selecao)

    pagina = corpo(sessao, "acompanhamento", enviada.pk)

    assert "se quiser desistir, você pode cancelá-la" in pagina
    assert reverse("portal:cancelar-inscricao", args=[enviada.pk]) in pagina


def test_suspensas_e_terminado_o_prazo_o_acompanhamento_nao_oferece_cancelar(
    sessao, inscricao_de_maria, selecao, api_client
):
    enviada = enviar(inscricao_de_maria)
    terminar(api_client, selecao)
    selecao.refresh_from_db()
    # A suspensão só nasce com o período aberto; aqui ela sobrevive ao término (`QE-2` da 194).
    from processo_seletivo.portal import views

    suspensao = type("Suspensao", (), {"desde": timezone.now() - timedelta(days=2)})()
    with pytest.MonkeyPatch.context() as troca:
        troca.setattr(views, "suspensao_aberta", lambda _edital: suspensao)
        pagina = corpo(sessao, "acompanhamento", enviada.pk)

    assert "As inscrições estão suspensas desde" in pagina
    assert "você pode cancelá-la" not in pagina
    assert reverse("portal:cancelar-inscricao", args=[enviada.pk]) not in pagina
    with pytest.raises(DomainError) as recusa:
        cancelamento.recusar(cancelamento.admissao(enviada, agora=timezone.now()))
    assert recusa.value.code == "registration_closed"


def test_suspensas_ninguem_cancela_contando_com_nova_inscricao(sessao, inscricao_de_maria, selecao):
    """Cancelar não se desfaz, e a tela prometia nova inscrição "até" o fim do período."""
    enviada = enviar(inscricao_de_maria)
    assert "Você pode fazer uma nova inscrição" in corpo(sessao, "cancelar-inscricao", enviada.pk)
    suspender(selecao)

    antes = corpo(sessao, "cancelar-inscricao", enviada.pk)
    conferencia = corpo(sessao, "inscricao", enviada.pk)
    assert cancelar(enviada).cancelada
    depois = corpo(sessao, "inscricao-cancelada", enviada.pk)

    assert "não poderá se inscrever de novo" in antes
    assert "Você pode fazer uma nova inscrição" not in antes
    assert "faça uma nova inscrição" not in conferencia
    assert "As inscrições desta seleção estão suspensas" in depois
    assert "encerradas" not in depois


def test_o_rascunho_fechado_se_consulta_e_nao_se_continua(
    sessao, inscricao_de_maria, selecao, api_client
):
    endereco = reverse("portal:inscricao", args=[inscricao_de_maria.pk])
    assert "Continuar inscrição" in corpo(sessao, "selecao", selecao.pk)
    assert "data-guardar" in corpo(sessao, "inscricao", inscricao_de_maria.pk)
    terminar(api_client, selecao)

    pagina = corpo(sessao, "selecao", selecao.pk)
    rascunho = corpo(sessao, "inscricao", inscricao_de_maria.pk)

    assert endereco in pagina
    assert "Consultar inscrição" in pagina
    assert "Continuar inscrição" not in pagina
    # Trocar a modalidade enviava o formulário sozinho, e o sistema recusava.
    assert "data-guardar" not in rascunho
    opcoes = re.findall(r'<input type="radio" name="modalidade"[^>]*>', rascunho)
    assert opcoes and all(" disabled" in opcao for opcao in opcoes)


def test_sem_data_de_nascimento_a_revisao_nao_oferece_o_envio(sessao, inscricao_de_maria):
    preencher(inscricao_de_maria)
    assert "Enviar inscrição" in corpo(sessao, "revisao", inscricao_de_maria.pk)
    CandidateIdentity.objects.filter(subject=MARIA.subject).update(data_nascimento=None)

    pagina = corpo(sessao, "revisao", inscricao_de_maria.pk)

    assert "Falta informar sua data de nascimento" in pagina
    assert "Enviar inscrição" not in pagina
    assert Inscricao.objects.get(pk=inscricao_de_maria.pk).status == Inscricao.Status.RASCUNHO
