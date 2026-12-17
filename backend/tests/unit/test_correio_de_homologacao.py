"""O correio da homologação: o coletor recebe tudo, e o destinatário permitido recebe de verdade.

**Nenhum caso alcança a rede.** Os dois mecanismos do backend — o real e o coletor — são trocados
por backends de registro deste arquivo, que guardam a mensagem numa lista e respondem o que o caso
pede.
O que se prova é a decisão e o resultado: quem recebe, e o que o chamador vê, porque o despacho dos
avisos e a convocação classificam exatamente isso.
"""

import smtplib

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage, get_connection
from django.core.mail.backends.base import BaseEmailBackend

from processo_seletivo.shared import correio_de_homologacao
from processo_seletivo.shared.correio_de_homologacao import EmailBackend, permitido

CAMINHO = "processo_seletivo.shared.correio_de_homologacao.EmailBackend"
AQUI = "tests.unit.test_correio_de_homologacao"


class _Registro(BaseEmailBackend):
    """Guarda o que recebe; a resposta de cada envio vem do `roteiro` (número ou exceção)."""

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently)
        type(self).argumentos = kwargs

    def send_messages(self, mensagens):
        resposta = type(self).roteiro.pop(0) if type(self).roteiro else 1
        if isinstance(resposta, BaseException):
            raise resposta
        if resposta:
            type(self).caixa.extend(mensagens)
        return resposta


class Real(_Registro):
    caixa = []
    roteiro = []
    argumentos = {}


class Coletor(_Registro):
    caixa = []
    roteiro = []
    argumentos = {}


@pytest.fixture(autouse=True)
def mecanismos(monkeypatch, settings):
    for classe in (Real, Coletor):
        classe.caixa = []
        classe.roteiro = []
        classe.argumentos = {}
    monkeypatch.setattr(EmailBackend, "mecanismo_real", f"{AQUI}.Real")
    monkeypatch.setattr(EmailBackend, "mecanismo_coletor", f"{AQUI}.Coletor")
    settings.EMAIL_BACKEND = CAMINHO
    settings.EMAIL_HOST = "smtp.institucional.test"
    settings.CORREIO_COLETOR_HOST = "correio"
    settings.CORREIO_COLETOR_PORTA = 1025
    settings.CORREIO_REAL_PERMITIDOS = ("@ifes.edu.br", "pessoa@gmail.com")


def _mensagem(*destinatarios):
    return EmailMessage(
        subject="Assunto", body="Corpo", from_email="nao-responda@ifes.edu.br", to=destinatarios
    )


# --- A lista -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("endereco", "esperado"),
    [
        ("servidor@ifes.edu.br", True),
        ("Servidor <SERVIDOR@IFES.EDU.BR>", True),
        ("pessoa@gmail.com", True),
        ("outra@gmail.com", False),
        # O domínio casa só depois do `@`: nem subdomínio, nem domínio que termina igual.
        ("servidor@cefor.ifes.edu.br", False),
        ("alguem@xifes.edu.br", False),
        ("candidato@exemplo.test", False),
        ("", False),
        ("sem-arroba", False),
    ],
)
def test_quem_a_lista_permite(endereco, esperado):
    assert permitido(endereco, ("@ifes.edu.br", "pessoa@gmail.com")) is esperado


# --- O envio -------------------------------------------------------------------------------------


def test_o_destinatario_permitido_recebe_de_verdade_e_o_coletor_guarda_a_copia():
    enviadas = _mensagem("servidor@ifes.edu.br").send(fail_silently=False)

    assert enviadas == 1
    assert [m.to for m in Real.caixa] == [["servidor@ifes.edu.br"]]
    assert [m.to for m in Coletor.caixa] == [["servidor@ifes.edu.br"]]


def test_o_destinatario_fora_da_lista_fica_so_no_coletor():
    enviadas = _mensagem("candidato@gmail.com").send(fail_silently=False)

    assert enviadas == 1
    assert Real.caixa == []
    assert [m.to for m in Coletor.caixa] == [["candidato@gmail.com"]]


def test_com_a_lista_vazia_nada_sai_do_coletor(settings):
    settings.CORREIO_REAL_PERMITIDOS = ()
    settings.EMAIL_HOST = ""

    _mensagem("servidor@ifes.edu.br").send(fail_silently=False)

    assert Real.caixa == []
    assert len(Coletor.caixa) == 1


def test_mensagem_com_um_destinatario_fora_da_lista_nao_vai_ao_real():
    _mensagem("servidor@ifes.edu.br", "candidato@gmail.com").send(fail_silently=False)

    assert Real.caixa == []
    assert len(Coletor.caixa) == 1


def test_a_recusa_do_servidor_real_chega_intacta_a_quem_envia():
    """É o que o despacho classifica: a recusa real, e não a aceitação do coletor."""
    recusa = smtplib.SMTPRecipientsRefused({"servidor@ifes.edu.br": (550, b"user unknown")})
    Real.roteiro = [recusa]

    with pytest.raises(smtplib.SMTPRecipientsRefused) as erro:
        _mensagem("servidor@ifes.edu.br").send(fail_silently=False)

    assert erro.value is recusa
    # A cópia foi antes: a equipe vê no coletor o que o servidor real recusou.
    assert len(Coletor.caixa) == 1


def test_zero_do_servidor_real_e_zero_para_quem_envia():
    Real.roteiro = [0]

    assert _mensagem("servidor@ifes.edu.br").send(fail_silently=False) == 0


def test_a_falha_da_copia_nao_muda_o_resultado_do_envio_real(caplog):
    Coletor.roteiro = [ConnectionRefusedError()]
    # O logger do projeto não propaga à raiz; o caso pendura o coletor do pytest nele.
    correio_de_homologacao.logger.addHandler(caplog.handler)
    try:
        enviadas = _mensagem("servidor@ifes.edu.br").send(fail_silently=False)
    finally:
        correio_de_homologacao.logger.removeHandler(caplog.handler)

    assert enviadas == 1
    assert len(Real.caixa) == 1
    assert "ConnectionRefusedError" in caplog.text
    # O endereço não vai ao log (FR-1279 da 066).
    assert "servidor@ifes.edu.br" not in caplog.text


def test_a_falha_do_coletor_para_destinatario_fora_da_lista_sobe():
    """Como antes deste backend: o coletor era o único destino, e a falha dele era a falha."""
    Coletor.roteiro = [ConnectionRefusedError()]

    with pytest.raises(ConnectionRefusedError):
        _mensagem("candidato@gmail.com").send(fail_silently=False)


def test_varias_mensagens_numa_conexao_contam_cada_destino():
    with get_connection() as conexao:
        enviadas = conexao.send_messages(
            [_mensagem("servidor@ifes.edu.br"), _mensagem("candidato@gmail.com")]
        )

    assert enviadas == 2
    assert len(Real.caixa) == 1
    assert len(Coletor.caixa) == 2


# --- A configuração ------------------------------------------------------------------------------


def test_o_coletor_recebe_o_endereco_do_compose_sem_conta_nem_cifra():
    get_connection()

    assert Coletor.argumentos == {
        "host": "correio",
        "port": 1025,
        "username": "",
        "password": "",
        "use_tls": False,
        "use_ssl": False,
    }
    # O real não recebe nada: lê os `EMAIL_*`, exatamente como o backend SMTP em produção.
    assert Real.argumentos == {}


def test_sem_coletor_o_backend_recusa_subir(settings):
    settings.CORREIO_COLETOR_HOST = ""

    with pytest.raises(ImproperlyConfigured, match="CORREIO_COLETOR_HOST"):
        get_connection()


def test_lista_sem_servidor_real_e_recusada(settings):
    settings.EMAIL_HOST = "  "

    with pytest.raises(ImproperlyConfigured, match="EMAIL_HOST"):
        get_connection()


def test_o_real_e_o_smtp_do_django_com_os_email_da_producao(monkeypatch, settings):
    """Construir não conecta: o caso confere a configuração das duas conexões, sem rede."""
    monkeypatch.setattr(EmailBackend, "mecanismo_real", correio_de_homologacao.MECANISMO_REAL)
    monkeypatch.setattr(EmailBackend, "mecanismo_coletor", correio_de_homologacao.MECANISMO_COLETOR)
    settings.EMAIL_PORT = 587
    settings.EMAIL_USE_TLS = True
    settings.EMAIL_HOST_USER = "gps"
    settings.EMAIL_HOST_PASSWORD = "segredo"
    settings.EMAIL_TIMEOUT = 20

    conexao = get_connection()

    assert (conexao.real.host, conexao.real.port) == ("smtp.institucional.test", 587)
    assert (conexao.real.use_tls, conexao.real.use_ssl) == (True, False)
    assert (conexao.real.username, conexao.real.timeout) == ("gps", 20)
    assert (conexao.coletor.host, conexao.coletor.port) == ("correio", 1025)
    assert (conexao.coletor.use_tls, conexao.coletor.username) == (False, "")
    assert conexao.real.connection is None and conexao.coletor.connection is None
