"""O correio da homologação: o coletor recebe tudo, e o destinatário permitido recebe de verdade.

**Para que serve.** Garantir, antes da produção, que o e-mail real funciona pelo **mesmo caminho**
que a produção usa: o backend SMTP do Django, com os `EMAIL_*` do ambiente (servidor institucional,
porta 587, STARTTLS, conta). Um relay feito pelo coletor provaria só que o coletor alcança o
servidor; este backend prova que a aplicação o alcança.

**A regra, mensagem a mensagem.**

- Destinatário em `CORREIO_REAL_PERMITIDOS` → uma cópia vai ao coletor (Mailpit) e a mensagem vai
  ao SMTP real. **O resultado é o do servidor real**: o número de aceitas e a exceção do `smtplib`
  sobem intactos, e por isso o despacho dos avisos (`avisos/domain/resposta.py`) e a convocação
  continuam registrando a recusa real, como registrariam em produção. A cópia ao coletor é melhor
  esforço: falhar nela não muda o resultado.
- Qualquer outro destinatário → só o coletor, como era antes deste backend.

Com a lista vazia, nada sai do coletor. Uma mensagem com mais de um destinatário só vai ao servidor
real se **todos** forem permitidos — hoje toda mensagem do sistema tem um destinatário só, e a regra
existe para que uma futura não vaze para quem não está na lista.

**Só homologação e desenvolvimento.** `config/settings/production.py` recusa este backend: lá todo
e-mail vai ao SMTP institucional, sem coletor e sem lista.

**O endereço não vai ao log.** O mesmo cuidado dos remetentes (`FR-1279` da `066`): a falha da cópia
registra o tipo do erro, e não para quem era a mensagem.
"""

import logging
from email.utils import parseaddr

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import get_connection
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger("processo_seletivo.correio")

#: O backend que entrega de verdade e o que coleta. São atributos de classe para que os testes os
#: troquem por backends de memória: nenhum teste deste módulo alcança a rede.
MECANISMO_REAL = "django.core.mail.backends.smtp.EmailBackend"
MECANISMO_COLETOR = "django.core.mail.backends.smtp.EmailBackend"


def permitido(endereco, permitidos):
    """O endereço casa com um item de `CORREIO_REAL_PERMITIDOS`.

    Os itens já chegam em minúsculas, lidos em `base.py`: um endereço inteiro, que casa igual, ou um
    `@domínio`, que casa no fim.
    """
    _, endereco = parseaddr(endereco or "")
    endereco = endereco.strip().lower()
    if "@" not in endereco:
        return False
    return any(
        endereco.endswith(item) if item.startswith("@") else endereco == item for item in permitidos
    )


class EmailBackend(BaseEmailBackend):
    mecanismo_real = MECANISMO_REAL
    mecanismo_coletor = MECANISMO_COLETOR

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently)
        host = getattr(settings, "CORREIO_COLETOR_HOST", "").strip()
        if not host:
            raise ImproperlyConfigured(
                "CORREIO_COLETOR_HOST: o correio de homologação precisa do coletor (o Mailpit do "
                "compose atende em 'correio')."
            )
        self.permitidos = tuple(getattr(settings, "CORREIO_REAL_PERMITIDOS", ()))
        if self.permitidos and not settings.EMAIL_HOST.strip():
            raise ImproperlyConfigured(
                "EMAIL_HOST: há destinatários em CORREIO_REAL_PERMITIDOS, e nenhum servidor real "
                "para entregar a eles."
            )
        # O coletor não autentica nem cifra: é o Mailpit da rede do compose.
        self.coletor = get_connection(
            self.mecanismo_coletor,
            fail_silently=fail_silently,
            host=host,
            port=settings.CORREIO_COLETOR_PORTA,
            username="",
            password="",
            use_tls=False,
            use_ssl=False,
        )
        # O real lê os `EMAIL_*`, exatamente como em produção. Não abre aqui: abre no primeiro
        # envio permitido, e a falha de abertura sobe pelo `send_messages`, onde o despacho a
        # classifica.
        self.real = get_connection(self.mecanismo_real, fail_silently=fail_silently, **kwargs)

    def _vai_ao_real(self, mensagem):
        destinatarios = mensagem.recipients()
        return bool(self.permitidos and destinatarios) and all(
            permitido(endereco, self.permitidos) for endereco in destinatarios
        )

    def _copiar_ao_coletor(self, mensagem):
        try:
            self.coletor.send_messages([mensagem])
        except Exception as erro:  # noqa: BLE001 — a cópia não decide o resultado do envio real
            logger.warning(
                "A cópia ao coletor falhou (%s); o envio real segue.",
                type(erro).__name__,
                extra={"code": "copia_ao_coletor_falhou", "operation": "correio.homologacao"},
            )

    def open(self):
        # O coletor abre como abria antes deste backend: fora do ar, o despacho para do mesmo jeito.
        return self.coletor.open()

    def close(self):
        try:
            self.coletor.close()
        finally:
            self.real.close()

    def send_messages(self, email_messages):
        if not email_messages:
            return 0
        aceitas = 0
        for mensagem in email_messages:
            if self._vai_ao_real(mensagem):
                self._copiar_ao_coletor(mensagem)
                aceitas += self.real.send_messages([mensagem]) or 0
            else:
                aceitas += self.coletor.send_messages([mensagem]) or 0
        return aceitas


__all__ = ["EmailBackend", "permitido"]
