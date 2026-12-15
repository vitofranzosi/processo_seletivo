"""O cancelamento pelo portal: consequências, código, confirmação e o que fica depois (187).

O caminho inteiro, pela sessão da titular: a conferência oferece "Cancelar esta inscrição"; as
consequências não alteram nada; o código vai para o e-mail principal; a confirmação exige código,
declaração e o botão; o resultado mostra os dois comprovantes; e o aviso vai a toda credencial
(FR-8911 a FR-8920, FR-8928).
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.identidade.application.associacao import associar_credencial
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.cancelamento import enviar, fechar_o_prazo
from tests.fixtures.candidato import JOAO, MARIA, identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CODIGO_NO_EMAIL = re.compile(r"^\s{4}(\d+)\s*$", re.MULTILINE)


@pytest.fixture
def enviada(inscricao_de_maria):
    return enviar(inscricao_de_maria)


@pytest.fixture
def sessao(client, enviada):
    identificar(client, MARIA)
    return client


def _url(nome, inscricao):
    return reverse(f"portal:{nome}", args=[inscricao.pk])


def _pedir_codigo(client, inscricao, mailoutbox, motivo="PERFIL_ERRADO"):
    resposta = client.post(_url("cancelar-inscricao", inscricao), {"motivo": motivo})
    assert resposta.status_code == 302
    assert resposta["Location"] == _url("confirmar-cancelamento", inscricao)
    mensagem = mailoutbox[-1]
    return CODIGO_NO_EMAIL.search(mensagem.body).group(1)


def _estado(inscricao):
    return Inscricao.objects.get(pk=inscricao.pk).status


# ---------------------------------------------------------------------------
# A oferta e as consequências (FR-8911, FR-8928, FR-8930, UX-1100)
# ---------------------------------------------------------------------------


def test_a_conferencia_oferece_cancelar_e_explica_a_regra(sessao, enviada):
    corpo = sessao.get(_url("inscricao", enviada)).content.decode()

    assert "Cancelar esta inscrição" in corpo
    assert _url("cancelar-inscricao", enviada) in corpo
    # A regra, onde a pessoa decide (FR-8930): quem, até quando, o que acontece, e depois.
    assert "Só você pode cancelar esta inscrição" in corpo
    assert "não pode ser desfeito" in corpo
    assert "faça uma nova inscrição" in corpo


def test_fora_do_prazo_a_conferencia_diz_que_terminou_e_nao_oferece(sessao, enviada, monkeypatch):
    fechar_o_prazo(monkeypatch)

    corpo = sessao.get(_url("inscricao", enviada)).content.decode()

    assert "Cancelar esta inscrição" not in corpo
    assert "O cancelamento era possível só durante o período de inscrições" in corpo


def test_as_consequencias_nao_alteram_nada(sessao, enviada, mailoutbox):
    resposta = sessao.get(_url("cancelar-inscricao", enviada))

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    assert "deixa de valer" in corpo
    assert "não passam" in corpo
    assert "O cancelamento não pode ser desfeito." in corpo
    # Voltar é a ação principal; continuar é a secundária (UX-1100).
    assert re.search(r'class="principal"[^>]*>Voltar sem cancelar', corpo)
    assert "Continuar para confirmar" in corpo
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA
    assert mailoutbox == []


def test_outra_pessoa_le_inexistente(client, enviada):
    """De outra pessoa, a mesma resposta de inscrição inexistente (FR-8903)."""
    identificar(client, JOAO)

    assert client.get(_url("cancelar-inscricao", enviada)).status_code == 404
    assert client.post(_url("confirmar-cancelamento", enviada), {}).status_code == 404
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


def test_fora_do_prazo_as_consequencias_recusam_com_o_prazo(sessao, enviada, monkeypatch):
    fechar_o_prazo(monkeypatch)

    resposta = sessao.get(_url("cancelar-inscricao", enviada), follow=True)

    assert "O prazo terminou em" in resposta.content.decode()
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


# ---------------------------------------------------------------------------
# A confirmação (FR-8912, FR-8913, UX-1101, UX-1102)
# ---------------------------------------------------------------------------


def test_o_codigo_vai_para_o_email_principal_e_a_tela_diz_para_onde(sessao, enviada, mailoutbox):
    _pedir_codigo(sessao, enviada, mailoutbox)

    assert mailoutbox[-1].to == [MARIA.email]
    corpo = sessao.get(_url("confirmar-cancelamento", enviada)).content.decode()
    assert f"Enviamos um código para {MARIA.email}" in corpo
    assert ">Cancelar minha inscrição</button>" in corpo
    assert "Motivo: Escolhi o perfil errado" in corpo


def test_sem_a_declaracao_nada_e_cancelado(sessao, enviada, mailoutbox):
    codigo = _pedir_codigo(sessao, enviada, mailoutbox)

    resposta = sessao.post(_url("confirmar-cancelamento", enviada), {"codigo": codigo})

    assert resposta.status_code == 422
    assert "Marque a declaração" in resposta.content.decode()
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


def test_com_codigo_errado_nada_e_cancelado(sessao, enviada, mailoutbox):
    codigo = _pedir_codigo(sessao, enviada, mailoutbox)
    errado = "000000" if codigo != "000000" else "111111"

    resposta = sessao.post(
        _url("confirmar-cancelamento", enviada), {"codigo": errado, "ciente": "sim"}
    )

    assert resposta.status_code == 422
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


# ---------------------------------------------------------------------------
# O caminho inteiro, e o que fica (FR-8917 a FR-8920, FR-8928)
# ---------------------------------------------------------------------------


def test_o_caminho_inteiro(sessao, enviada, mailoutbox, django_capture_on_commit_callbacks):
    registro = identificar(sessao, MARIA)
    associar_credencial(registro, "maria.trabalho@exemplo.test", "maria.trabalho@exemplo.test")
    codigo = _pedir_codigo(sessao, enviada, mailoutbox)
    antes = len(mailoutbox)

    # O aviso sai depois do commit (FR-8918): aqui, o commit é o fim do bloco.
    with django_capture_on_commit_callbacks(execute=True):
        resposta = sessao.post(
            _url("confirmar-cancelamento", enviada), {"codigo": codigo, "ciente": "sim"}
        )

    assert resposta.status_code == 302
    assert resposta["Location"] == _url("inscricao-cancelada", enviada)
    assert _estado(enviada) == Inscricao.Status.CANCELADA

    # O aviso a toda credencial da conta (FR-8917): é o alarme de quem não cancelou nada.
    avisos = mailoutbox[antes:]
    destinatarios = sorted(endereco for mensagem in avisos for endereco in mensagem.to)
    assert destinatarios == sorted([MARIA.email, "maria.trabalho@exemplo.test"])
    assert all("cancelada" in mensagem.subject.lower() for mensagem in avisos)
    assert enviada.protocolo in avisos[0].body

    # O resultado: quando, os dois comprovantes e o caminho para nova inscrição (FR-8920).
    corpo = sessao.get(_url("inscricao-cancelada", enviada)).content.decode()
    assert "Inscrição cancelada" in corpo
    assert _url("comprovante-de-cancelamento", enviada) in corpo
    assert _url("comprovante", enviada) in corpo
    assert "Fazer nova inscrição" in corpo

    # O comprovante de cancelamento, em PDF (FR-8919).
    pdf = sessao.get(_url("comprovante-de-cancelamento", enviada))
    assert pdf.status_code == 200
    assert pdf["Content-Type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")
    assert f"Cancelamento {enviada.protocolo}.pdf" in pdf["Content-Disposition"]

    # O comprovante do envio continua, com a faixa do cancelamento, e sem reenviar confirmação.
    comprovante = sessao.get(_url("comprovante", enviada)).content.decode()
    assert "Inscrição cancelada em" in comprovante
    assert "Enviar a confirmação de novo" not in comprovante
    assert sessao.get(_url("comprovante-pdf", enviada)).status_code == 200


def test_a_cancelada_nunca_volta_a_ser_editavel(sessao, enviada, mailoutbox):
    codigo = _pedir_codigo(sessao, enviada, mailoutbox)
    sessao.post(_url("confirmar-cancelamento", enviada), {"codigo": codigo, "ciente": "sim"})

    for nome in ("inscricao", "cancelar-inscricao", "confirmar-cancelamento"):
        resposta = sessao.get(_url(nome, enviada))
        assert resposta.status_code == 302, nome
        assert resposta["Location"] == _url("inscricao-cancelada", enviada), nome
    assert sessao.get(_url("revisao", enviada))["Location"] == _url("comprovante", enviada)
    # Acompanhamento e recurso não a oferecem: voltam à inscrição, que leva ao cancelamento.
    assert sessao.get(_url("acompanhamento", enviada))["Location"] == _url("inscricao", enviada)


def test_minhas_inscricoes_mostra_a_cancelada(sessao, enviada, mailoutbox):
    codigo = _pedir_codigo(sessao, enviada, mailoutbox)
    sessao.post(_url("confirmar-cancelamento", enviada), {"codigo": codigo, "ciente": "sim"})

    corpo = sessao.get(reverse("portal:inscricoes")).content.decode()

    assert "Inscrição cancelada em" in corpo
    assert enviada.protocolo in corpo
    assert "Ver cancelamento" in corpo
    assert "Continuar inscrição" not in corpo
