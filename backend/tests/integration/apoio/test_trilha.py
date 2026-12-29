"""As mudanças na conta e nos documentos ficam na trilha, sem valor nem nome (235, US5)."""

import json

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.application import associacao, credenciais
from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity
from processo_seletivo.interface.views import OPERACOES
from tests.fixtures.candidato import MARIA, identificar, pdf
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _eventos(*operacoes):
    return list(
        RegistroAuditoria.objects.filter(operation__in=operacoes).order_by(
            "occurred_at", "event_id"
        )
    )


def test_trocar_o_principal_e_auditado_e_so_quando_troca(client):
    conta = identificar(client, MARIA)
    nova = associacao.associar_credencial(conta, "nova@exemplo.test", "nova@exemplo.test")
    for _ in range(2):
        client.post(reverse("portal:conta-principal", args=[nova.id]))
    (evento,) = _eventos("TROCAR_EMAIL_PRINCIPAL")
    assert (evento.aggregate_id, evento.actor_subject) == (conta.pk, conta.subject)
    assert evento.correlation_id
    assert CandidateEmail.objects.get(pk=nova.pk).principal


def test_corrigir_o_cadastro_diz_os_campos_e_nunca_os_valores(client):
    conta = identificar(client, MARIA)
    dados = {"nome": "Maria Souza", "cpf": conta.cpf_normalizado, "data_nascimento": "02/01/2000"}
    for _ in range(2):
        client.post(reverse("portal:meus-dados"), dados)
    (evento,) = _eventos("ALTERAR_CADASTRO")
    assert sorted(evento.detalhe["campos"]) == ["data_nascimento", "nome"]
    gravado = json.dumps(evento.detalhe) + evento.reason
    for valor in ("Souza", "Silva", conta.cpf_normalizado, "2000"):
        assert valor not in gravado


def test_reconciliar_e_retomar_ficam_na_conta_que_permanece():
    antiga = associacao.criar_identidade_com("antiga@exemplo.test", "antiga@exemplo.test")
    credenciais.reconciliar(
        antiga, email_canonico="outra@exemplo.test", email_como_informado="outra@exemplo.test"
    )
    vazia = associacao.criar_identidade_com("vazia@exemplo.test", "vazia@exemplo.test")
    descartada = vazia.pk
    assert associacao.retomar(vazia=vazia, destino=antiga)
    reconciliada, retomada = _eventos("RECONCILIAR_CONTA", "RETOMAR_CONTA")
    assert {reconciliada.aggregate_id, retomada.aggregate_id} == {antiga.pk}
    assert retomada.detalhe == {"conta_descartada": str(descartada)}
    assert not CandidateIdentity.objects.filter(pk=descartada).exists()


def test_o_documento_substituido_se_distingue_do_que_ficou(client, maria):
    rota = reverse("portal:enviar-documento", args=[maria.id, DOCUMENTO_DE_TODOS])
    client.post(rota, {"arquivo": pdf("rg-frente.pdf", b"a" * 10)})
    client.post(rota, {"arquivo": pdf("rg-frente-e-verso.pdf", b"b" * 30)})
    client.post(reverse("portal:remover-documento", args=[maria.id, DOCUMENTO_DE_TODOS]))
    primeiro, segundo = _eventos("ANEXAR")
    (removido,) = _eventos("REMOVER")
    assert primeiro.detalhe["resumo"] != segundo.detalhe["resumo"]
    assert primeiro.detalhe["tamanho"] < segundo.detalhe["tamanho"]
    assert removido.detalhe == segundo.detalhe
    for evento in (primeiro, segundo, removido):
        assert "rg-frente" not in json.dumps(evento.detalhe) + evento.reason


def test_toda_operacao_da_conta_tem_rotulo():
    for operacao in (
        "ASSOCIAR_CREDENCIAL",
        "REMOVER_CREDENCIAL",
        "TROCAR_EMAIL_PRINCIPAL",
        "ALTERAR_CADASTRO",
        "RECONCILIAR_CONTA",
        "RETOMAR_CONTA",
    ):
        assert OPERACOES[operacao] != operacao
