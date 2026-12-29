"""A mensagem de teste: o único gesto do diagnóstico com efeito fora do sistema (224, FR-12637).

**É o único módulo desta app que envia mensagem** (D-005), e nenhuma verificação o importa: o
catálogo, as sondas e a execução da `222` continuam sem enviar nada (`FR-12402` da `222`), e
`tests/test_diagnostico_e_ponta.py` recusa o import. A mensagem de teste não é verificação: é um
gesto de pessoa, com confirmação, limite contado e trilha.

**O destinatário não é parâmetro** (FR-12637, D-007). É o e-mail da pessoa da entrada
institucional que pede, lido do registro dela. Nenhuma função daqui recebe endereço: um parâmetro
ignorado é mais fraco do que um parâmetro que não existe, e é isso que torna o teste inútil para
quem quisesse usar o correio da instituição para escrever a terceiros.

**Fora da fila dos avisos** (FR-12642, D-006). O que o teste prova é o terceiro degrau — o servidor
aceita. Passar pela fila provaria a fila, que tem verificação própria, e mostraria "pendente" em
vez de uma resposta.

**A classe da recusa, e nunca a resposta do servidor** (FR-12644, FR-12663). A resposta de um
servidor de correio repete a conta que ele recusou e o endereço de quem ia receber. O registro, a
tela e o log guardam a classe do erro e o lugar em que ele nasceu, pelo mesmo `sem_mensagem` da
`222` — e, quando há, o código numérico da resposta, que não identifica ninguém.

**É a décima terceira situação da `FR-084` da `010`**, e a única que não é comunicação com
candidato: vai só à caixa institucional de quem a pediu, não leva dado de ninguém, e nenhum ato do
certame a dispara.
"""

import hashlib
import logging
import re
import smtplib
import ssl

from django.conf import settings
from django.core.mail import EmailMessage, get_connection
from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.diagnostico.application import acesso
from processo_seletivo.diagnostico.application.executar import ambiente
from processo_seletivo.diagnostico.domain import degraus, limites, nomes
from processo_seletivo.diagnostico.domain.erro import sem_mensagem
from processo_seletivo.diagnostico.sondas.correio import NAO_ENTREGAM, SMTP
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.correio import responder_a

logger = logging.getLogger("processo_seletivo.diagnostico")

#: A data da revisão da `FR-084` da `010` que admite a décima terceira situação (224, FR-12661).
#: Constante, e não leitura de `specs/` ao enviar, pela razão escrita em
#: `convocacao/application/comunicar.py`: o contêiner de produção não carrega a árvore de
#: documentação. Quem confere as duas é `tests/test_situacoes_de_mensagem.py`.
REVISAO_DA_FR_084_PELA_224 = "2026-12-24"

#: A trava do limite por hora: duas confirmações simultâneas não contam ao mesmo tempo.
TRAVA_DO_LIMITE = (
    int.from_bytes(hashlib.sha256(b"diagnostico:mensagem-de-teste").digest()[:8], "big") >> 1
)

OPERACAO_DO_ENVIO = "ambiente.mensagem_de_teste"
OPERACAO_DO_RECEBIMENTO = "ambiente.recebimento_informado"

SEM_DESTINATARIO = "mensagem_sem_destinatario"
CORREIO_NAO_ENTREGA = "correio_nao_entrega"
LIMITE_ATINGIDO = "limite_de_mensagens_de_teste"
INEXISTENTE = "mensagem_de_teste_inexistente"
DE_OUTRA_PESSOA = "recebimento_de_outra_pessoa"
NAO_ACEITA = "mensagem_nao_aceita"
FORA_DA_VALIDADE = "mensagem_fora_da_validade"
RECEBIMENTO_INVALIDO = "recebimento_invalido"

# O endereço público vem do cabeçalho da requisição, já conferido contra os endereços admitidos.
# Aqui só passa o que pode ser nome de servidor: ele vai para o assunto de uma mensagem.
_SO_SERVIDOR = re.compile(r"^[A-Za-z0-9.\-]+(:\d{1,5})?$")


def correio_entrega() -> bool:
    """O mecanismo de envio deste ambiente entrega mensagem a alguém? (FR-12639)"""
    return settings.EMAIL_BACKEND not in NAO_ENTREGAM


def _endereco(endereco_publico):
    endereco = str(endereco_publico or "").strip()
    return endereco if _SO_SERVIDOR.match(endereco) else ""


def _nome_do_ambiente(endereco_publico):
    nome = "produção" if ambiente() == nomes.PRODUCAO else "desenvolvimento"
    endereco = _endereco(endereco_publico)
    return f"{nome} — {endereco}" if endereco else nome


def assunto(endereco_publico="") -> str:
    endereco = _endereco(endereco_publico)
    return f"[GPS] Mensagem de teste — {endereco}" if endereco else "[GPS] Mensagem de teste"


def corpo(mensagem, endereco_publico="") -> str:
    """O texto da mensagem (FR-12643): sem link, sem veredito, sem dado de ninguém."""
    quando = timezone.localtime(mensagem.pedida_em)
    return (
        "Esta é uma mensagem de teste do GPS, o sistema de processos seletivos.\n"
        "\n"
        f'Você a pediu na página "Diagnóstico do ambiente", em {quando:%d/%m/%Y} às '
        f"{quando:%H:%M}.\n"
        f"Ambiente: {_nome_do_ambiente(endereco_publico)}\n"
        f"Referência do teste: {mensagem.referencia}\n"
        "\n"
        "Ela prova que o servidor de correio aceitou o envio. Para registrar que ela\n"
        "chegou, volte à página e informe o recebimento: se estava na caixa de entrada\n"
        "ou no lixo eletrônico.\n"
        "\n"
        "Se você não pediu este teste, avise a administração do sistema. Esta mensagem\n"
        "não dá acesso a nada, e não pede resposta.\n"
    )


def _na_janela(agora):
    from processo_seletivo.diagnostico.models import MensagemDeTeste

    return MensagemDeTeste.objects.filter(pedida_em__gt=agora - limites.JANELA_DAS_MENSAGENS)


def _proxima(agora):
    """Quando a próxima mensagem pode sair: uma janela depois da mais antiga das que contam."""
    pedidas = list(
        _na_janela(agora)
        .order_by("-pedida_em")
        .values_list("pedida_em", flat=True)[: limites.MENSAGENS_POR_JANELA]
    )
    return pedidas[-1] + limites.JANELA_DAS_MENSAGENS if pedidas else agora


def _recusa_do_limite(agora):
    proxima = timezone.localtime(_proxima(agora))
    return DomainError(
        LIMITE_ATINGIDO,
        f"As {limites.MENSAGENS_POR_JANELA} mensagens de teste desta hora já foram enviadas. A "
        f"próxima pode sair a partir das {proxima:%H:%M}.",
        429,
    )


def _recusa_previa(pessoa):
    """O que impede o envio antes de contar o limite: sem endereço, ou sem correio que entregue."""
    if not (pessoa.email or "").strip():
        return DomainError(
            SEM_DESTINATARIO,
            "A sua entrada institucional não trouxe um endereço de e-mail. Sem ele, não há para "
            "onde enviar o teste.",
            422,
        )
    if not correio_entrega():
        return DomainError(
            CORREIO_NAO_ENTREGA,
            "O correio deste ambiente não entrega mensagens. O teste só existe onde há servidor "
            "de correio configurado.",
            409,
        )
    return None


def conferir(ator, *, endereco_publico="", agora=None):
    """O que a confirmação mostra antes do botão (FR-12641). Não grava e não envia."""
    pessoa = acesso.exigir_pessoa(ator)
    agora = agora or timezone.now()
    enviadas = _na_janela(agora).count()
    restam = max(limites.MENSAGENS_POR_JANELA - enviadas, 0)
    recusa = _recusa_previa(pessoa)
    if recusa is None and restam == 0:
        recusa = _recusa_do_limite(agora)
    return {
        "destinatario": (pessoa.email or "").strip(),
        "remetente": settings.DEFAULT_FROM_EMAIL,
        "assunto": assunto(endereco_publico),
        "limite": limites.MENSAGENS_POR_JANELA,
        "restam": restam,
        "validade_em_dias": limites.VALIDADE_DO_TESTE.days,
        "recusa": recusa,
    }


def _trava_do_limite():
    # Trava consultiva de transação: solta sozinha no fim dela. Fora do PostgreSQL é no-op, como as
    # outras travas do sistema — o SQLite serializa a escrita inteira.
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [TRAVA_DO_LIMITE])


def _classe_da_recusa(erro) -> str:
    """A classe do erro do envio. `SMTPException` é `OSError`: as específicas vêm antes."""
    if isinstance(erro, smtplib.SMTPAuthenticationError):
        return degraus.AUTENTICACAO
    if isinstance(erro, smtplib.SMTPSenderRefused):
        return degraus.REMETENTE
    if isinstance(erro, smtplib.SMTPRecipientsRefused):
        return degraus.DESTINATARIO
    if isinstance(erro, (smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected)):
        return degraus.CONEXAO
    if isinstance(erro, smtplib.SMTPException):
        return degraus.OUTRA
    if isinstance(erro, TimeoutError):
        return degraus.TEMPO_ESGOTADO
    if isinstance(erro, (ssl.SSLError, OSError)):
        return degraus.CONEXAO
    return degraus.OUTRA


def _despachar(mensagem, destinatario, endereco_publico) -> str:
    """Envia, e devolve a classe da recusa — vazia quando o servidor aceitou. Nunca levanta."""
    canal = None
    try:
        opcoes = {}
        if settings.EMAIL_BACKEND == SMTP:
            # O tempo-limite do teste, e não o do envio aos candidatos: quem espera é uma pessoa.
            opcoes["timeout"] = limites.TEMPO_DO_ENVIO.total_seconds()
        canal = get_connection(fail_silently=False, **opcoes)
        aceitas = EmailMessage(
            subject=assunto(endereco_publico),
            body=corpo(mensagem, endereco_publico),
            from_email=settings.DEFAULT_FROM_EMAIL,
            # Um destinatário, sem cópia e sem cópia oculta (FR-12642).
            to=[destinatario],
            # Sem Edital, a resposta volta a quem envia (238, FR-14035).
            reply_to=responder_a(settings.DEFAULT_FROM_EMAIL),
            connection=canal,
        ).send(fail_silently=False)
    except Exception as erro:  # noqa: BLE001 — toda recusa é o resultado do teste
        classe = _classe_da_recusa(erro)
        logger.error(
            "A mensagem de teste não foi aceita (%s): %s%s.",
            classe,
            sem_mensagem(erro),
            f", resposta {erro.smtp_code}"
            if isinstance(getattr(erro, "smtp_code", None), int)
            else "",
            extra={"code": "diagnostico_mensagem_de_teste_nao_aceita"},
        )
        return classe
    finally:
        # O servidor que recusa a conta deixa a conexão aberta: o envio do Django só a fecha
        # quando conseguiu abri-la inteira. Sem isto, cada teste recusado deixaria um soquete.
        if canal is not None:
            try:
                canal.close()
            except Exception:  # noqa: BLE001, S110 — fechar o que não abriu não é notícia
                pass
    return "" if aceitas else degraus.OUTRA


def enviar(ator, *, endereco_publico="", correlation_id=""):
    """Grava a tentativa, envia, registra o desfecho e a trilha (contracts/mensagem-de-teste.md).

    Devolve a `MensagemDeTeste`, aceita ou não: a mensagem não aceita **não é erro deste caso de
    uso**, é o resultado do teste. O que levanta `DomainError` é o que impede a tentativa.
    """
    from processo_seletivo.diagnostico.models import MensagemDeTeste

    pessoa = acesso.exigir_pessoa(ator)
    recusa = _recusa_previa(pessoa)
    if recusa is not None:
        raise recusa
    destinatario = pessoa.email.strip()

    # A tentativa é contada e gravada **antes** do envio, sob a trava (D-008): duas confirmações
    # simultâneas não passam as duas pelo limite, e o processo que morrer no meio deixa uma
    # tentativa contada e não aceita.
    with transaction.atomic():
        _trava_do_limite()
        agora = timezone.now()
        if _na_janela(agora).count() >= limites.MENSAGENS_POR_JANELA:
            raise _recusa_do_limite(agora)
        mensagem = MensagemDeTeste.objects.create(autor=pessoa, pedida_em=agora)

    classe = _despachar(mensagem, destinatario, endereco_publico)

    with transaction.atomic():
        mensagem.envio = degraus.NAO_ACEITA if classe else degraus.ACEITA
        mensagem.recusa = classe
        mensagem.save(update_fields=["envio", "recusa"])
        record_event(
            actor=ator,
            permission=acesso.PERMISSAO,
            operation=OPERACAO_DO_ENVIO,
            aggregate=mensagem,
            now=timezone.now(),
            correlation_id=correlation_id,
            new_state=mensagem.envio,
            new_revision=None,
            # Sem endereço, sem resposta do servidor: o desfecho e a classe (D-013).
            detalhe={"envio": mensagem.envio, "recusa": mensagem.recusa},
        )
    return mensagem


def informar_recebimento(ator, mensagem_id, resposta, *, correlation_id=""):
    """O segundo gesto: quem pediu diz se a mensagem chegou, e onde (FR-12647, FR-12648)."""
    from processo_seletivo.diagnostico.models import MensagemDeTeste

    pessoa = acesso.exigir_pessoa(ator)
    if resposta not in degraus.RECEBIMENTOS:
        raise DomainError(
            RECEBIMENTO_INVALIDO,
            "Informe se a mensagem chegou à caixa de entrada ou ao lixo eletrônico, ou se não "
            "chegou.",
            422,
        )
    with transaction.atomic():
        mensagem = MensagemDeTeste.objects.select_for_update().filter(id=mensagem_id).first()
        if mensagem is None:
            raise DomainError(INEXISTENTE, "Esta mensagem de teste não existe.", 404)
        if mensagem.autor_id != pessoa.id:
            raise DomainError(
                DE_OUTRA_PESSOA,
                "Só quem pediu a mensagem de teste pode informar o recebimento dela.",
                403,
            )
        if mensagem.envio != degraus.ACEITA:
            raise DomainError(
                NAO_ACEITA,
                "O servidor de correio não aceitou esta mensagem: não há recebimento a informar.",
                409,
            )
        agora = timezone.now()
        if agora - mensagem.pedida_em > limites.VALIDADE_DO_TESTE:
            raise DomainError(
                FORA_DA_VALIDADE,
                f"Este teste tem mais de {limites.VALIDADE_DO_TESTE.days} dias e não vale mais. "
                "Envie outra mensagem de teste.",
                409,
            )
        anterior = mensagem.recebimento
        mensagem.recebimento = resposta
        mensagem.recebimento_em = agora
        mensagem.save(update_fields=["recebimento", "recebimento_em"])
        record_event(
            actor=ator,
            permission=acesso.PERMISSAO,
            operation=OPERACAO_DO_RECEBIMENTO,
            aggregate=mensagem,
            now=agora,
            correlation_id=correlation_id,
            previous_state=anterior,
            new_state=resposta,
            new_revision=None,
            detalhe={"recebimento": resposta},
        )
    return mensagem


def mais_recente():
    """A mensagem de teste mais recente, de qualquer pessoa — é ela que diz o estado de agora."""
    from processo_seletivo.diagnostico.models import MensagemDeTeste

    return MensagemDeTeste.objects.select_related("autor").order_by("-pedida_em").first()


__all__ = [
    "REVISAO_DA_FR_084_PELA_224",
    "assunto",
    "conferir",
    "corpo",
    "correio_entrega",
    "enviar",
    "informar_recebimento",
    "mais_recente",
]
