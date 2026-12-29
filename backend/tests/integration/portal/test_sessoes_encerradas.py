"""A saída de um e-mail encerra as outras sessões da conta (237, FR-13911, SC-7302)."""

from datetime import timedelta

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.identidade.application import associacao, credenciais
from processo_seletivo.identidade.models import CandidateIdentity
from tests.fixtures.candidato import MARIA, identificar
from tests.fixtures.recuperacao import (
    NOVO,
    PERDIDO,
    codigo_da_caixa,
    conta_com_inscricao,
    dentro,
    enderecos,
    provar,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def duas_caixas(selecao):
    conta, inscricao = conta_com_inscricao(selecao)
    nova = associacao.associar_credencial(conta, NOVO, NOVO)
    credenciais.tornar_principal(conta, nova.pk)
    return conta, inscricao


def _remover(client, conta, email=PERDIDO):
    alvo = conta.credenciais.get(email_canonico=email)
    return client.post(reverse("portal:conta-remover", args=[alvo.pk]))


def test_remover_por_uma_derruba_as_outras(duas_caixas):
    conta, inscricao = duas_caixas
    dela, celular, colega = Client(), Client(), Client()
    provar(dela, NOVO), provar(celular, NOVO), provar(colega, PERDIDO)
    assert {dentro(c) for c in (dela, celular, colega)} == {str(conta.pk)}

    _remover(dela, conta)

    assert dentro(dela) == str(conta.pk)
    for outra in (celular, colega):
        # O comprovante decide pela sessão antes de ler a inscrição: tem de levar à entrada, com a
        # volta, e não dizer que a página não existe.
        resposta = outra.get(reverse("portal:comprovante", args=[inscricao.pk]))
        assert resposta.status_code == 302
        assert resposta["Location"].startswith(reverse("portal:acesso"))
        assert dentro(outra) is None
        assert "portal_identidade" not in outra.session


def test_a_convocacao_tambem_leva_a_entrada(duas_caixas):
    conta, inscricao = duas_caixas
    dela, outra = Client(), Client()
    provar(dela, NOVO), provar(outra, PERDIDO)
    _remover(dela, conta)
    resposta = outra.get(reverse("portal:convocacao", args=[inscricao.pk]))
    assert resposta["Location"].startswith(reverse("portal:acesso"))


def test_quem_entra_de_novo_entra(duas_caixas):
    conta, _ = duas_caixas
    dela, celular = Client(), Client()
    provar(dela, NOVO), provar(celular, NOVO)
    _remover(dela, conta)
    assert dentro(celular) is None
    provar(celular, NOVO)
    assert dentro(celular) == str(conta.pk)


def test_sem_corte_toda_sessao_vale_e_com_corte_a_sem_instante_cai(duas_caixas):
    """A sessão de antes da `237` não guardou instante: vale até a conta ter um corte."""
    conta, _ = duas_caixas
    antiga = Client()
    identificar(antiga, MARIA)
    assert dentro(antiga) == str(conta.pk)
    credenciais.encerrar_sessoes(conta, timezone.now())
    assert dentro(antiga) is None


def test_o_convite_deixado_aberto_nao_entra_depois(duas_caixas):
    """A prova do e-mail é de antes do corte: a sessão que nasce dela já vem encerrada (D-003).

    É o computador compartilhado: a pessoa provou o e-mail, deixou a página aberta e concluiu em
    casa. O convite vencido entra na conta que o e-mail abre **naquele momento**.
    """
    conta, _ = duas_caixas
    conta.credenciais.filter(email_canonico=NOVO).delete()
    sem_email = CandidateIdentity.objects.create(
        subject="cand:legada",
        nome_civil="Outra",
        cpf_normalizado="98765432100",
        created_at=timezone.now(),
    )
    from tests.fixtures.recuperacao import inscricao_enviada

    inscricao_enviada(duas_caixas[1].edital, subject=sem_email.subject, email=NOVO)
    largado = Client()
    assert provar(largado, NOVO)["Location"] == reverse("portal:acesso-reconciliar")
    # Noutro lugar, o mesmo e-mail passa a abrir a conta, e as sessões dela se encerram.
    associacao.associar_credencial(conta, NOVO, NOVO)
    credenciais.encerrar_sessoes(conta, timezone.now())
    largado.post(reverse("portal:acesso-reconciliar"), {"acao": "continuar"})
    assert dentro(largado) is None


def test_o_ato_que_esperava_a_trava_rele_a_sessao(duas_caixas):
    """A sessão valia no começo da requisição, e o corte veio antes da gravação.

    O código do endereço novo é recente: quem decide é a prova que abriu a **sessão**.
    """
    conta, _ = duas_caixas
    antes = timezone.now() - timedelta(minutes=1)
    alvo = conta.credenciais.get(email_canonico=PERDIDO)
    novo = {"email_canonico": "intruso@exemplo.test", "email_como_informado": "Intruso"}
    credenciais.encerrar_sessoes(conta, timezone.now())
    for sessao in (antes, None):
        for ato in (
            lambda s=sessao: credenciais.adicionar(conta, sessao=s, **novo),
            lambda s=sessao: credenciais.tornar_principal(conta, alvo.pk, sessao=s),
            lambda s=sessao: credenciais.remover(conta, alvo.pk, sessao=s),
        ):
            with pytest.raises(credenciais.SessaoEncerrada):
                ato()
    assert enderecos(conta) == sorted([(NOVO, True), (PERDIDO, False)])


def test_pela_tela_o_ato_da_sessao_antiga_leva_a_entrada(duas_caixas, monkeypatch):
    """A conferência do começo passa, e o corte chega antes da trava."""
    conta, _ = duas_caixas
    colega = Client()
    provar(colega, PERDIDO)
    original = credenciais._travar_a_conta

    def corta_antes(identidade, sessao=credenciais.FORA_DE_SESSAO):
        CandidateIdentity.objects.filter(pk=identidade.pk).update(sessoes_desde=timezone.now())
        return original(identidade, sessao)

    monkeypatch.setattr(credenciais, "_travar_a_conta", corta_antes)
    alvo = conta.credenciais.get(email_canonico=NOVO)
    for rota in ("portal:conta-principal", "portal:conta-remover"):
        colega = Client()
        provar(colega, PERDIDO)
        resposta = colega.post(reverse(rota, args=[alvo.pk]))
        assert resposta["Location"] == reverse("portal:acesso"), rota
    assert enderecos(conta) == sorted([(NOVO, True), (PERDIDO, False)])


def test_o_acrescimo_comum_continua(duas_caixas):
    conta, _ = duas_caixas
    dela = Client()
    provar(dela, NOVO)
    dela.post(reverse("portal:conta-adicionar"), {"email": "terceiro@exemplo.test"})
    dela.post(reverse("portal:acesso-codigo"), {"codigo": codigo_da_caixa("terceiro@exemplo.test")})
    assert "terceiro@exemplo.test" in dict(enderecos(conta))


def test_a_tela_de_remover_diz_a_consequencia(duas_caixas):
    conta, _ = duas_caixas
    dela = Client()
    provar(dela, NOVO)
    alvo = conta.credenciais.get(email_canonico=PERDIDO)
    corpo = dela.get(reverse("portal:conta-remover", args=[alvo.pk])).content.decode()
    assert "precisará entrar de novo" in corpo
