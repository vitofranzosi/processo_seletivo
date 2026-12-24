"""O correio, contra um servidor falso: configurado e conectado, e nunca enviado (222).

A conversa é conferida no servidor: a verificação abre, autentica e fecha, e o que **não** pode
aparecer no que ele ouviu é `MAIL`, `RCPT` e `DATA` (FR-12402, FR-12427).
"""

import socket

import pytest
from django.core import mail

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.sondas import correio
from tests.integration.diagnostico.conftest import contexto

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

DE_ENVIO = {"MAIL", "RCPT", "DATA"}


def test_o_mecanismo_que_nao_entrega_e_nao_configurado(settings):
    """O caso-limite "ambiente de desenvolvimento": não é falha, e não é prontidão."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    assert correio.configuracao(contexto()).situacao == nomes.NAO_CONFIGURADO
    assert correio.conexao(contexto()).situacao == nomes.NAO_CONFIGURADO


def test_a_configuracao_mostra_o_servidor_e_so_a_presenca_da_senha(correio_falso, settings):
    """FR-12426, FR-12403, FR-12405."""
    servidor = correio_falso()
    settings.EMAIL_USE_TLS = True

    lida = correio.configuracao(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert f"127.0.0.1:{servidor.porta}" in lida.evidencia
    assert "senha presente" in lida.evidencia
    assert settings.EMAIL_HOST_PASSWORD not in lida.evidencia
    assert settings.EMAIL_HOST_USER not in lida.evidencia.replace("selecao@exemplo.test", "")
    assert "Não prova que o servidor responde" in lida.evidencia
    # Ler a configuração não contata ninguém.
    assert servidor.ouvidos == []


def test_sem_senha_ou_sem_seguranca_a_configuracao_e_atencao(correio_falso, settings):
    correio_falso()
    settings.EMAIL_USE_TLS = True
    settings.EMAIL_HOST_PASSWORD = ""
    assert correio.configuracao(contexto()).situacao == nomes.ATENCAO


def test_sem_servidor_ou_sem_remetente_e_nao_configurado(correio_falso, settings):
    correio_falso()
    settings.DEFAULT_FROM_EMAIL = " "
    lida = correio.configuracao(contexto())
    assert lida.situacao == nomes.NAO_CONFIGURADO and "remetente" in lida.evidencia


def test_a_conexao_aceita_autentica_e_nao_envia_nada(correio_falso):
    """FR-12427, FR-12402."""
    servidor = correio_falso()

    lida = correio.conexao(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert "Nenhuma mensagem foi enviada" in lida.evidencia
    assert "Não prova que uma mensagem é aceita nem entregue" in lida.evidencia
    assert "AUTH" in servidor.ouvidos and "QUIT" in servidor.ouvidos
    assert not DE_ENVIO & set(servidor.ouvidos)
    assert mail.outbox == []


def test_a_evidencia_diz_o_que_a_conexao_fez_de_fato(correio_falso, settings):
    """FR-12410: sem conta declarada não houve autenticação, e a frase não pode dizer que houve."""
    servidor = correio_falso()
    com_conta = correio.conexao(contexto()).evidencia
    assert "autenticou com a conta declarada" in com_conta
    assert "sem segurança na conexão" in com_conta  # o servidor falso não fala STARTTLS

    settings.EMAIL_HOST_USER = ""
    settings.EMAIL_HOST_PASSWORD = ""
    servidor.ouvidos.clear()
    sem_conta = correio.conexao(contexto())
    assert sem_conta.situacao == nomes.OPERACIONAL
    assert "sem autenticar, porque nenhuma conta está declarada" in sem_conta.evidencia
    assert "AUTH" not in servidor.ouvidos


def test_a_conta_recusada_e_falha_e_a_senha_nao_aparece(correio_falso, settings):
    servidor = correio_falso(aceita_a_conta=False)

    lida = correio.conexao(contexto())
    assert lida.situacao == nomes.FALHA
    assert "o servidor recusou a conta (SMTPAuthenticationError)" in lida.evidencia
    assert settings.EMAIL_HOST_PASSWORD not in lida.evidencia
    assert "conta recusada" not in lida.evidencia  # a resposta do servidor não é repetida
    assert not DE_ENVIO & set(servidor.ouvidos)


def test_o_servidor_que_nao_se_apresenta_e_falha(correio_falso):
    correio_falso(apresenta_se=False)
    lida = correio.conexao(contexto())
    assert lida.situacao == nomes.FALHA
    assert "SMTPServerDisconnected" in lida.evidencia


def test_a_porta_fechada_e_falha(correio_falso, settings):
    correio_falso()
    with socket.socket() as livre:
        livre.bind(("127.0.0.1", 0))
        settings.EMAIL_PORT = livre.getsockname()[1]
    lida = correio.conexao(contexto())
    assert lida.situacao == nomes.FALHA
    assert "a porta recusou a conexão" in lida.evidencia


def test_o_nome_que_nao_resolve_e_falha(correio_falso, settings):
    correio_falso()
    settings.EMAIL_HOST = "smtp.nao-existe.invalid"
    lida = correio.conexao(contexto())
    assert lida.situacao == nomes.FALHA
    assert "smtp.nao-existe.invalid" in lida.evidencia


def test_a_fila_desligada_nao_se_aplica(settings):
    settings.AVISOS_AOS_CANDIDATOS = False
    assert correio.fila_dos_avisos(contexto()).situacao == nomes.NAO_SE_APLICA


def test_a_fila_vazia_e_operacional(settings):
    """FR-12431: as duas consultas rodam de verdade, contra as tabelas dos avisos."""
    settings.AVISOS_AOS_CANDIDATOS = True
    lida = correio.fila_dos_avisos(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert "Últimas 24 horas: 0 aceitos" in lida.evidencia


def test_aviso_parado_alem_do_limite_e_atencao(settings, monkeypatch):
    settings.AVISOS_AOS_CANDIDATOS = True
    settings.AVISOS_ALERTA_DE_PENDENTE_MIN = 10
    monkeypatch.setattr(correio, "_parados", lambda agora: 17)
    monkeypatch.setattr(correio, "_das_ultimas_24_horas", lambda agora: (312, 2, 0))
    lida = correio.fila_dos_avisos(contexto())
    assert lida.situacao == nomes.ATENCAO
    assert "17 avisos pendentes há mais de 10 minutos" in lida.evidencia
    assert "312 aceitos pelo servidor de correio, 2 em nova tentativa" in lida.evidencia
