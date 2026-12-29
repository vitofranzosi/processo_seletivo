"""O convite por e-mail para acompanhar as inscrições de um Edital (233, FR-13503).

**É a décima sétima situação da `FR-084` da `010`**, e não vai a candidato: vai a quem a equipe
convidou, no endereço que ela digitou, e só por esse gesto.

**O link não autentica** (P-001 da `010`): ele abre a página que manda o código para este mesmo
e-mail. Encaminhado, não abre nada a quem não ler a caixa da pessoa convidada.
"""

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.urls import reverse

from processo_seletivo.apoio.application import envios
from processo_seletivo.apoio.domain import nomes as dos_envios
from processo_seletivo.publicacoes.application.atendimento import contato_vigente
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared import correio
from processo_seletivo.unidades.application import identificacao

logger = logging.getLogger("processo_seletivo.captacao")

#: A data da revisão da `FR-084` da `010` que admite a décima sétima situação. Constante, e não
#: leitura de `specs/`: quem confere as duas é `tests/test_situacoes_de_mensagem.py`.
REVISAO_DA_FR_084_PELA_233 = "2026-12-28"


def compor(convite, agora):
    versao = effective_version(edital_id=convite.edital_id, at=agora)
    return correio.compor(
        "captacao/mensagem/convite",
        {
            **correio.moldura(identificacao.da_unidade(convite.edital.institution_scope)),
            "nome": convite.nome,
            "edital": f"{convite.edital.number}/{convite.edital.year}",
            "titulo": versao.content.get("title") or "",
            "link": settings.ENDERECO_DO_PORTAL
            + reverse("interface:central-de-captacao-convite", args=[convite.pk]),
        },
    )


def enviar(convite, agora):
    """Se o servidor de correio aceitou. A falha não desfaz o convite: a tela a mostra."""
    try:
        mensagem = compor(convite, agora)
        email = EmailMultiAlternatives(
            subject=mensagem.assunto,
            body=mensagem.texto,
            from_email=settings.DEFAULT_FROM_EMAIL or None,
            to=[convite.email_canonico],
            reply_to=correio.responder_a(
                settings.DEFAULT_FROM_EMAIL, contato_vigente(convite.edital_id).email
            ),
            headers=dict(correio.CABECALHOS),
        )
        email.attach_alternative(mensagem.html, "text/html")
        envios.enviar(email, tipo=dos_envios.CONVITE_PARA_ACOMPANHAR)
    except Exception as erro:  # noqa: BLE001 — o convite já está gravado
        # Só a classe: a resposta do servidor de correio repete o endereço de quem ia receber.
        logger.error("convite_para_acompanhar_nao_enviado: %s", type(erro).__name__)
        return False
    type(convite).objects.filter(pk=convite.pk).update(enviado_em=agora)
    return True
