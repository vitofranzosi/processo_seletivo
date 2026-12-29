"""O que a titular fica sabendo, e o que a trilha guarda (237, US4; FR-13940 a FR-13951)."""

import re

import pytest
from django.core import mail
from django.test import Client
from django.urls import get_resolver

from processo_seletivo.apoio.models import EnvioDeMensagem
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.application import associacao, recuperacao
from processo_seletivo.identidade.models import RecuperacaoDeAcesso
from tests.fixtures.autoridades import declarar_canal
from tests.fixtures.correio_falso import correio_falso  # noqa: F401
from tests.fixtures.recuperacao import (
    LUCIA,
    NOVO,
    PAULO,
    PERDIDO,
    aprovada,
    confirmar_cpf,
    conta_com_inscricao,
    dentro,
    enderecos,
    pedir,
    provar,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SEGUNDO = "segundo@exemplo.test"


@pytest.fixture
def conta(selecao):
    declarar_canal("contato@exemplo.test")
    dela = conta_com_inscricao(selecao)[0]
    associacao.associar_credencial(dela, SEGUNDO, SEGUNDO)
    mail.outbox.clear()
    return dela


def test_o_pedido_avisa_todos_os_emails_da_conta(conta):
    pedir(conta)
    assert sorted(m.to[0] for m in mail.outbox) == sorted([PERDIDO, SEGUNDO])
    for mensagem in mail.outbox:
        assert mensagem.subject.startswith("Pediram para trocar o e-mail da sua conta")
        assert "Nada mudou ainda" in mensagem.body
        assert "contato@exemplo.test" in mensagem.body


def test_a_efetivacao_avisa_os_que_sairam_pela_ultima_vez(conta):
    aprovada(conta)
    ana = Client()
    provar(ana, NOVO)
    mail.outbox.clear()
    confirmar_cpf(ana)
    assert sorted(m.to[0] for m in mail.outbox) == sorted([PERDIDO, SEGUNDO])
    for mensagem in mail.outbox:
        assert mensagem.subject.startswith("O e-mail da sua conta mudou")
        assert "não receberá outros avisos dela" in mensagem.body
        assert "Para desfazer, será preciso provar quem você é" in mensagem.body


def test_o_email_novo_vai_encoberto_e_sem_link_que_altere(conta):
    aprovada(conta)
    ana = Client()
    provar(ana, NOVO)
    confirmar_cpf(ana)
    avisos = [m for m in mail.outbox if m.to[0] in (PERDIDO, SEGUNDO)]
    assert len(avisos) == 4
    for mensagem in avisos:
        for forma in (mensagem.body, mensagem.alternatives[0][0]):
            assert NOVO not in forma
            assert "an•••@exemplo.test" in forma
        assert not re.search(r"https?://", mensagem.body)


def test_os_envios_ficam_registrados(conta):
    pedir(conta)
    registrados = EnvioDeMensagem.objects.filter(pessoa=conta.subject)
    assert set(registrados.values_list("tipo", "endereco", "resultado")) == {
        ("PEDIDO_DE_RECUPERACAO", PERDIDO, "ACEITA"),
        ("PEDIDO_DE_RECUPERACAO", SEGUNDO, "ACEITA"),
    }


def test_a_falha_do_correio_nao_desfaz_o_ato(conta, correio_falso):  # noqa: F811
    correio_falso(aceita_o_destinatario=False)
    feito = pedir(conta)
    assert RecuperacaoDeAcesso.objects.filter(pk=feito.pk).exists()
    assert EnvioDeMensagem.objects.filter(resultado="FALHA_DEFINITIVA").count() == 2


def test_nao_ha_rota_nem_ato_que_reverta(conta):
    assert not [n for n in dir(recuperacao) if "revert" in n or "desfaz" in n]
    nomes = [str(n) for n in get_resolver().reverse_dict if isinstance(n, str)]
    assert not [n for n in nomes if "reverter" in n]


def test_desfazer_e_outra_recuperacao(conta):
    """O golpista entrou. A titular prova quem é, e a segunda tira o e-mail dele."""
    aprovada(conta)
    dele, dela = Client(), Client()
    provar(dele, NOVO), confirmar_cpf(dele)
    aprovada(conta, email="titular@exemplo.test")
    provar(dela, "titular@exemplo.test"), confirmar_cpf(dela)
    assert enderecos(conta) == [("titular@exemplo.test", True)]
    assert dentro(dele) is None and dentro(dela) == str(conta.pk)


# --- A trilha -------------------------------------------------------------------------------------


def test_cada_passo_vai_a_trilha_com_autor_e_motivo_e_sem_dado_pessoal(conta):
    feito = pedir(conta, motivo="Perdeu a caixa.")
    recuperacao.aprovar(PAULO, feito.pk)
    recuperacao.encerrar(LUCIA, feito.pk, motivo="E-mail errado.")
    aprovada(conta)
    ana = Client()
    provar(ana, NOVO), confirmar_cpf(ana)

    eventos = RegistroAuditoria.objects.filter(operation__startswith="RECUPERA").order_by(
        "occurred_at"
    )
    assert [(e.operation, e.actor_subject) for e in eventos] == [
        ("RECUPERACAO_PEDIR", LUCIA.subject),
        ("RECUPERACAO_APROVAR", PAULO.subject),
        ("RECUPERACAO_ENCERRAR", LUCIA.subject),
        ("RECUPERACAO_PEDIR", LUCIA.subject),
        ("RECUPERACAO_APROVAR", PAULO.subject),
        ("RECUPERAR_ACESSO", conta.subject),
    ]
    assert eventos[0].reason == "Perdeu a caixa." and eventos[2].reason == "E-mail errado."
    assert eventos[0].detalhe["prova"] == "REQUERIMENTO_ASSINADO"
    assert eventos[0].institution_scope == LUCIA.institution_scope
    for evento in eventos:
        texto = f"{evento.reason} {evento.detalhe} {evento.new_state} {evento.aggregate_id}"
        assert "@" not in texto and "12345678909" not in texto and "99999-0000" not in texto


def test_os_nomes_dos_atos_existem_nas_telas():
    from processo_seletivo.apoio.domain import frases
    from processo_seletivo.interface import views

    rotulos = next(
        valor
        for valor in vars(views).values()
        if isinstance(valor, dict) and "RETOMAR_CONTA" in valor
    )
    for operacao in ("PEDIR", "APROVAR", "ENCERRAR"):
        assert f"RECUPERACAO_{operacao}" in rotulos
    assert "RECUPERAR_ACESSO" in rotulos and "RECUPERAR_ACESSO" in frases.ATOS_DA_PESSOA
