"""Correio — configuração, conexão e fila dos avisos (222, FR-12426, FR-12427, FR-12431).

**Nenhuma verificação daqui envia mensagem** (FR-12402). A conexão abre, negocia a segurança,
autentica e fecha: é o que o passo 4 da seção de correio do manual mandava colar no terminal.

São três degraus dos cinco que o parecer de 24/12/2026 pediu que não se confundissem: configurado,
conexão e autenticação — e, em `entrada.py`, aceito pelo servidor e entrada concluída. O que fica
entre eles, a mensagem de teste e o recebimento confirmado, é da feature da página.
"""

import smtplib
import socket
import ssl
from datetime import timedelta

from django.conf import settings
from django.core.mail import get_connection
from django.db.models import Count

from processo_seletivo.diagnostico.domain import nomes, tolerancias
from processo_seletivo.diagnostico.sondas.base import Leitura

SMTP = "django.core.mail.backends.smtp.EmailBackend"
# Os mesmos que as settings de produção recusam: recebem a mensagem e não a entregam a ninguém.
NAO_ENTREGAM = frozenset(
    {
        "django.core.mail.backends.console.EmailBackend",
        "django.core.mail.backends.dummy.EmailBackend",
        "django.core.mail.backends.locmem.EmailBackend",
        "django.core.mail.backends.filebased.EmailBackend",
    }
)

# A classe do erro dita em palavras. A mensagem da exceção não é usada: ela repete o que o servidor
# respondeu, e isso pode trazer a conta (FR-12403).
MOTIVOS = (
    (smtplib.SMTPAuthenticationError, "o servidor recusou a conta"),
    (smtplib.SMTPNotSupportedError, "o servidor não oferece a segurança pedida nesta porta"),
    (smtplib.SMTPServerDisconnected, "a conexão abriu e o servidor não se apresentou"),
    (ssl.SSLError, "a negociação de segurança falhou"),
    (socket.gaierror, "o nome do servidor não foi encontrado"),
    (ConnectionRefusedError, "a porta recusou a conexão"),
    (TimeoutError, "o servidor não respondeu no tempo"),
)


def _servidor():
    return f"{settings.EMAIL_HOST}:{settings.EMAIL_PORT}"


def configuracao(contexto) -> Leitura:
    mecanismo = settings.EMAIL_BACKEND
    if mecanismo in NAO_ENTREGAM:
        return Leitura(
            nomes.NAO_CONFIGURADO,
            "O mecanismo de envio deste ambiente não entrega mensagem a ninguém.",
        )
    faltam = [
        rotulo
        for rotulo, presente in (
            ("servidor", bool(settings.EMAIL_HOST)),
            ("remetente", bool(settings.DEFAULT_FROM_EMAIL.strip())),
        )
        if not presente
    ]
    if faltam:
        return Leitura(nomes.NAO_CONFIGURADO, f"Falta declarar: {', '.join(faltam)}.")
    seguranca = "com STARTTLS" if settings.EMAIL_USE_TLS else "sem segurança na conexão"
    senha = "presente" if settings.EMAIL_HOST_PASSWORD else "ausente"
    frase = (
        f"Servidor {_servidor()}, {seguranca}; remetente {settings.DEFAULT_FROM_EMAIL}; senha "
        f"{senha}. Não prova que o servidor responde."
    )
    if not settings.EMAIL_HOST_PASSWORD or not settings.EMAIL_USE_TLS:
        return Leitura(nomes.ATENCAO, frase)
    return Leitura(nomes.OPERACIONAL, frase)


def conexao(contexto) -> Leitura:
    if settings.EMAIL_BACKEND in NAO_ENTREGAM or not settings.EMAIL_HOST:
        return Leitura(nomes.NAO_CONFIGURADO, "Não há servidor de correio declarado para conectar.")
    opcoes = {}
    if settings.EMAIL_BACKEND == SMTP:
        # O tempo-limite da verificação, e não o do envio: quem espera aqui é o diagnóstico.
        # Meio segundo abaixo do limite da verificação: a falha por tempo esgotado precisa chegar
        # como falha desta sonda, e não como a execução dizendo que o tempo acabou.
        opcoes["timeout"] = max(min(contexto.resta() - 0.5, settings.EMAIL_TIMEOUT), 1)
    canal = get_connection(fail_silently=False, **opcoes)
    try:
        canal.open()
    except Exception as erro:  # noqa: BLE001 — qualquer recusa é a resposta desta verificação
        motivo = next(
            (texto for classe, texto in MOTIVOS if isinstance(erro, classe)),
            "a conexão não se completou",
        )
        return Leitura(
            nomes.FALHA,
            f"Não conectou a {_servidor()}: {motivo} ({type(erro).__name__}). Nenhuma mensagem "
            "foi enviada.",
        )
    finally:
        try:
            canal.close()
        except Exception:  # noqa: BLE001, S110 — fechar o que não abriu não é notícia
            pass
    # A frase diz o que a conexão fez de fato (FR-12410): o Django só negocia a segurança com
    # `EMAIL_USE_TLS`, e só autentica quando há conta declarada.
    feito = [f"Conectou a {_servidor()}"]
    feito.append("negociou a segurança" if settings.EMAIL_USE_TLS else "sem segurança na conexão")
    feito.append(
        "autenticou com a conta declarada"
        if settings.EMAIL_HOST_USER
        else "sem autenticar, porque nenhuma conta está declarada"
    )
    return Leitura(
        nomes.OPERACIONAL,
        f"{', '.join(feito[:-1])} e {feito[-1]}. Nenhuma mensagem foi enviada. Não prova que uma "
        "mensagem é aceita nem entregue.",
    )


def _parados(agora):
    """Quantos destinatários elegíveis, com endereço, passaram do limite sem tentativa nenhuma."""
    from processo_seletivo.avisos.application.comando import origens_em_espera
    from processo_seletivo.avisos.domain import nomes as dos_avisos
    from processo_seletivo.avisos.models import DestinatarioDoAviso

    limite = timedelta(minutes=settings.AVISOS_ALERTA_DE_PENDENTE_MIN)
    janela = timedelta(hours=settings.AVISOS_JANELA_DE_DESPACHO_HORAS)
    return (
        DestinatarioDoAviso.objects.filter(
            aviso__solicitado_em__gt=agora - janela,
            aviso__solicitado_em__lt=agora - limite,
            aviso__interrupcao__isnull=True,
            elegibilidade=dos_avisos.ELEGIVEL,
            tentativas__isnull=True,
        )
        .exclude(endereco="")
        .exclude(aviso__origem__in=origens_em_espera())
        .count()
    )


def _das_ultimas_24_horas(agora):
    """`(aceitos, em nova tentativa, que não saíram)` — quantidades, e nenhum destinatário."""
    from processo_seletivo.avisos.domain import nomes as dos_avisos
    from processo_seletivo.avisos.models import ResultadoDaTentativa

    contagem = dict(
        ResultadoDaTentativa.objects.filter(registrado_em__gt=agora - tolerancias.JANELA_DA_FILA)
        .values_list("resultado")
        .annotate(total=Count("id"))
    )
    return (
        contagem.get(dos_avisos.ACEITA, 0),
        contagem.get(dos_avisos.FALHA_TEMPORARIA, 0),
        contagem.get(dos_avisos.FALHA_DEFINITIVA, 0) + contagem.get(dos_avisos.INDETERMINADA, 0),
    )


def fila_dos_avisos(contexto) -> Leitura:
    """Para o sistema inteiro, e não por aviso: é o sinal que só existia na página de um aviso."""
    if not getattr(settings, "AVISOS_AOS_CANDIDATOS", False):
        return Leitura(nomes.NAO_SE_APLICA, "Os avisos aos candidatos estão desligados.")
    parados = _parados(contexto.agora)
    aceitos, em_nova_tentativa, nao_sairam = _das_ultimas_24_horas(contexto.agora)
    ultimas = (
        f"Últimas 24 horas: {aceitos} aceitos pelo servidor de correio, {em_nova_tentativa} em "
        f"nova tentativa, {nao_sairam} que não saíram."
    )
    minutos = settings.AVISOS_ALERTA_DE_PENDENTE_MIN
    if parados:
        return Leitura(
            nomes.ATENCAO,
            f"{parados} avisos pendentes há mais de {minutos} minutos, sem nenhuma tentativa. "
            + ultimas,
        )
    return Leitura(
        nomes.OPERACIONAL, f"Nenhum aviso parado há mais de {minutos} minutos. " + ultimas
    )
