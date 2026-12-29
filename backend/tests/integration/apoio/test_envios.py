"""Toda mensagem ao candidato fora da fila dos avisos deixa registro (235, US4).

Sete mensagens e três desfechos do correio: aceita, recusada em definitivo e fora do ar (SC-7103).
"""

import re
from contextlib import suppress
from types import SimpleNamespace

import pytest
from django.core import mail
from django.core.mail import EmailMultiAlternatives
from django.urls import reverse

from processo_seletivo.apoio.application import envios as servico
from processo_seletivo.apoio.domain import nomes
from processo_seletivo.apoio.models import EnvioDeMensagem
from processo_seletivo.avisos.domain import nomes as dos_avisos
from processo_seletivo.convocacao.application import comunicar
from processo_seletivo.identidade.application import mensagem as do_acesso
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.application import mensagem as da_inscricao
from tests.fixtures.candidato import MARIA, identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

DESTINO = "Maria.Silva@Exemplo.test"
COMUNS = {
    "protocolo": "INS-2026-AAAA2222",
    "verificacao": "AAAA",
    "selecao": "Seleção",
    "edital": "1/2026",
    "perfil": "Docente",
    "curso": "Docente",
    "modalidade": "Ampla",
    "quando": "hoje",
    "documentos": [],
    "endereco": "http://localhost/",
    "assinatura": "Cefor/Ifes",
}


def _convocacao(monkeypatch):
    """Só a parte que envia: a composição da convocação tem suíte própria."""
    monkeypatch.setattr(comunicar, "_modelos", lambda _modelo: ("", ""))
    monkeypatch.setattr(comunicar, "identificacao_do_modelo", lambda *_a, **_k: "modelo")
    monkeypatch.setattr(comunicar, "_renderizar", lambda *_a: ("<p>x</p>", "assunto", "corpo"))
    comunicar.enviar_mensagem_de_convocacao(
        para=DESTINO,
        dados={"escolha": SimpleNamespace(modelo="x")},
        inscricao=SimpleNamespace(pk=None, identity_subject=MARIA.subject),
    )


MENSAGENS = {
    nomes.CODIGO_DE_ACESSO: lambda _m: do_acesso.enviar_codigo(para=DESTINO, codigo="123456"),
    nomes.MUDANCA_NO_ACESSO: lambda _m: do_acesso.avisar_mudanca_de_credencial(
        para=DESTINO, endereco="x@y.test", acao="adicionado", atendimento="", pessoa=MARIA.subject
    ),
    nomes.PEDIDO_DE_RECUPERACAO: lambda _m: do_acesso.avisar_pedido_de_recuperacao(
        destinatarios=[DESTINO], endereco="x@y.test", escopo="cefor", pessoa=MARIA.subject
    ),
    nomes.CONFIRMACAO_DA_INSCRICAO: lambda _m: da_inscricao.enviar_comprovante(
        para=DESTINO, dados=COMUNS, pessoa=MARIA.subject
    ),
    nomes.AVISO_DE_CANCELAMENTO: lambda _m: da_inscricao.enviar_aviso_de_cancelamento(
        destinatarios=[DESTINO], dados=COMUNS, pessoa=MARIA.subject
    ),
    nomes.RECIBO_DA_RENUNCIA: lambda _m: da_inscricao.enviar_recibo_da_renuncia(
        destinatarios=[DESTINO], dados=COMUNS, renuncia_id="x", pessoa=MARIA.subject
    ),
    nomes.RENUNCIA_SEM_EFEITO: lambda _m: da_inscricao.enviar_aviso_de_renuncia_sem_efeito(
        destinatarios=[DESTINO], dados=COMUNS, renuncia_id="x", pessoa=MARIA.subject
    ),
    nomes.CONVOCACAO: _convocacao,
}


def test_sao_as_oito_mensagens_do_vocabulario():
    assert set(MENSAGENS) == set(nomes.MENSAGENS)


@pytest.mark.parametrize("tipo", MENSAGENS)
def test_aceita_recusada_e_fora_do_ar(tipo, correio_falso, settings, envios, monkeypatch):  # noqa: F811
    servidor = correio_falso()
    MENSAGENS[tipo](monkeypatch)
    correio_falso(aceita_o_destinatario=False)
    MENSAGENS[tipo](monkeypatch)
    settings.EMAIL_PORT = 1  # ninguém atende
    MENSAGENS[tipo](monkeypatch)

    aceita, recusada, fora = envios(tipo=tipo)
    assert aceita.resultado == dos_avisos.ACEITA
    assert recusada.resultado == dos_avisos.FALHA_DEFINITIVA
    assert "550" in recusada.detalhe_tecnico
    assert fora.resultado == dos_avisos.FALHA_TEMPORARIA
    assert "não se abriu" in fora.detalhe_tecnico
    for registro in (aceita, recusada, fora):
        assert registro.endereco == DESTINO.lower()
        assert registro.pessoa == ("" if tipo == nomes.CODIGO_DE_ACESSO else MARIA.subject)
        assert DESTINO.lower() not in registro.detalhe_tecnico.lower()
        assert re.fullmatch(r"<.+@exemplo\.test>", registro.identificador)
    # O identificador guardado é o que saiu na mensagem: é por ele que o correio a acha.
    assert aceita.identificador in str(servidor.mensagens[-1])


def test_se_o_registro_nao_grava_a_mensagem_sai_do_mesmo_jeito(monkeypatch, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

    def quebrado(*_a, **_k):
        raise RuntimeError

    monkeypatch.setattr(EnvioDeMensagem.objects, "create", quebrado)
    assert do_acesso.enviar_codigo(para=DESTINO, codigo="123456") is True
    assert len(mail.outbox) == 1


def test_o_processo_que_cai_no_meio_deixa_indeterminado(envios, monkeypatch):
    """`BaseException`, como o sinal que derruba o processo: nada depois dele corre (EC-5)."""

    class Derrubado(BaseException):
        pass

    def cai(*_a, **_k):
        raise Derrubado

    monkeypatch.setattr(EmailMultiAlternatives, "send", cai)
    with suppress(Derrubado):
        servico.enviar(
            EmailMultiAlternatives("a", "b", "x@exemplo.test", [DESTINO]),
            tipo=nomes.CODIGO_DE_ACESSO,
        )
    (registro,) = envios()
    assert registro.resultado == dos_avisos.INDETERMINADA


def test_o_codigo_pelo_portal_liga_o_envio_ao_pedido(client, envios):
    client.post(reverse("portal:acesso"), {"email": "nova@exemplo.test"})
    pedido = DesafioDeAcesso.objects.get()
    (registro,) = envios()
    assert (registro.pedido_id, registro.endereco) == (pedido.id, "nova@exemplo.test")
    assert registro.correlacao


def test_o_codigo_de_quem_acompanha_nao_e_mensagem_a_candidato(envios):
    do_acesso.enviar_codigo(
        para=DESTINO, codigo="123456", finalidade=DesafioDeAcesso.Finalidade.ACOMPANHAR
    )
    assert len(mail.outbox) == 1
    assert envios() == []


def test_o_registro_nao_guarda_assunto_corpo_nem_codigo(envios):
    do_acesso.enviar_codigo(para=DESTINO, codigo="654321")
    (registro,) = envios()
    gravado = " ".join(str(getattr(registro, c.attname)) for c in registro._meta.fields)
    assert "654321" not in gravado and "código" not in gravado.lower().replace("codigo", "")


def test_a_confirmacao_do_envio_pelo_portal_diz_de_qual_inscricao(client, pronta, envios):
    identificar(client, MARIA)
    client.post(reverse("portal:revisao", args=[pronta.id]), {"veracidade": "on", "ciencia": "on"})
    (registro,) = envios(tipo=nomes.CONFIRMACAO_DA_INSCRICAO)
    assert (registro.inscricao_id, registro.pessoa) == (pronta.id, MARIA.subject)
