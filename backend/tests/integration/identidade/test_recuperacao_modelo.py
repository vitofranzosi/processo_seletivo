"""As regras da recuperação que o banco garante, por qualquer caminho (237, FR-13920)."""

import uuid
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from processo_seletivo.identidade.models import (
    VALIDADE_DA_APROVACAO,
    CandidateIdentity,
    RecuperacaoDeAcesso,
    novo_subject,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def conta():
    return CandidateIdentity.objects.create(subject=novo_subject(), created_at=timezone.now())


def linha(dela, email="nova@exemplo.test", **campos):
    agora = timezone.now()
    dados = {
        "id": uuid.uuid4(),
        "conta": dela,
        "institution_scope": "cefor",
        "email_canonico": email,
        "email_como_informado": email,
        "prova": "PRESENCIAL",
        "recebido_em": agora,
        "motivo": "Perdeu a caixa.",
        "pedido_por": "lucia",
        "pedido_em": agora,
        **campos,
    }
    return RecuperacaoDeAcesso.objects.create(**dados)


def recusa(nome, **campos):
    with pytest.raises(IntegrityError, match=nome), transaction.atomic():
        linha(campos.pop("dela", None) or conta(), **campos)


def test_quem_pediu_nao_aprova_nem_gravando_direto():
    recusa("ck_recuperacao_por_duas_pessoas", aprovado_por="lucia", aprovado_em=timezone.now())


def test_uma_em_aberto_por_conta_e_por_email():
    dela = conta()
    linha(dela)
    recusa("uq_recuperacao_aberta_por_conta", dela=dela, email="outra@exemplo.test")
    recusa("uq_recuperacao_aberta_por_email")


def test_a_encerrada_nao_impede_outra():
    dela = conta()
    linha(
        dela,
        encerrado_em=timezone.now(),
        encerrado_por="lucia",
        motivo_do_encerramento="E-mail errado.",
    )
    assert linha(dela).pk


def test_um_desfecho_so_e_sempre_com_quem_e_por_que():
    agora = timezone.now()
    aprovada = {"aprovado_por": "paulo", "aprovado_em": agora}
    encerrada = {
        "encerrado_por": "lucia",
        "encerrado_em": agora,
        "motivo_do_encerramento": "Não pediu.",
    }
    recusa("ck_recuperacao_efetivada_so_aprovada", efetivado_em=agora)
    recusa("ck_recuperacao_efetivada_so_aprovada", efetivado_em=agora, **aprovada, **encerrada)
    recusa("ck_recuperacao_aprovada_por_alguem", aprovado_em=agora)
    recusa("ck_recuperacao_encerrada_com_motivo", encerrado_em=agora, encerrado_por="lucia")
    recusa("ck_recuperacao_com_motivo", motivo="")


def test_a_aprovacao_vence_sozinha():
    agora = timezone.now()
    feita = linha(conta(), aprovado_por="paulo", aprovado_em=agora)
    assert feita.situacao(agora) == "APROVADA"
    assert list(RecuperacaoDeAcesso.aprovadas(agora)) == [feita]
    depois = agora + VALIDADE_DA_APROVACAO
    assert feita.situacao(depois) == "VENCIDA"
    assert not RecuperacaoDeAcesso.aprovadas(depois).exists()
    assert feita.situacao(depois - timedelta(seconds=1)) == "APROVADA"
