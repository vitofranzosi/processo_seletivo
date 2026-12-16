import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.utils import timezone

from processo_seletivo.coincidencias.application import notificacoes
from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.seguranca.models import Vinculo

pytestmark = pytest.mark.django_db


def _pessoa(username, email):
    return get_user_model().objects.create_user(username=username, email=email)


def test_avisa_presidencia_sem_pii_e_sem_caixa_institucional(
    settings, caso_de_cpf_da_maria, caplog
):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    cenario = caso_de_cpf_da_maria
    _pessoa("presidente.real", "presidente@example.test")
    MembroComissao.objects.create(
        processo=cenario.caso.edital.processo,
        identity_subject="presidente.real",
        display_label="Presidência",
        funcao=Funcao.PRESIDENTE,
        ativo=True,
        criado_em=timezone.now(),
        criado_por="teste",
    )

    notificacoes.notificar(cenario.caso.id)

    # Sem a caixa institucional desde a `193` (FR-9550): ela vinha da regra do Edital.
    assert {mensagem.to[0] for mensagem in mail.outbox} == {"presidente@example.test"}
    texto = "\n".join(f"{item.subject}\n{item.body}" for item in mail.outbox)
    assert cenario.caso.cpf_normalizado not in texto
    assert cenario.inscricao.nome not in texto
    assert cenario.inscricao.email not in texto
    assert cenario.inscricao.protocolo not in texto
    assert "Minhas atividades" in texto


def test_sem_presidencia_avisa_gestor_vigente(settings, caso_de_cpf_da_maria):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    cenario = caso_de_cpf_da_maria
    pessoa = _pessoa("pessoa-gestora", "gestora@example.test")
    Vinculo.objects.create(
        pessoa=pessoa,
        escopo=cenario.caso.edital.processo.institution_scope,
        papel="gestor",
        concedido_em=timezone.now(),
        concedido_por="teste",
        motivo="Teste da contingência",
    )

    notificacoes.notificar(cenario.caso.id)

    assert {mensagem.to[0] for mensagem in mail.outbox} == {"gestora@example.test"}


def test_falha_do_email_nao_escapa_para_o_envio(monkeypatch, caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    enviados = []

    def falhar_um(*, para, caso):
        enviados.append(para)
        if len(enviados) == 1:
            raise RuntimeError("smtp indisponível")

    falhas = []
    monkeypatch.setattr(notificacoes, "_entregar", falhar_um)
    monkeypatch.setattr(
        notificacoes,
        "destinatarios",
        lambda **kwargs: ("primeiro@example.test", "segundo@example.test"),
    )
    monkeypatch.setattr(
        notificacoes.logger, "exception", lambda mensagem, **kwargs: falhas.append(mensagem)
    )

    notificacoes.notificar(cenario.caso.id)

    assert falhas == ["Falha ao enviar aviso operacional de CPF coincidente."]
    assert enviados == ["primeiro@example.test", "segundo@example.test"]
