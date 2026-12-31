"""A conta de quem enviou inscrição, e os dois lados da recuperação de acesso (237)."""

import re
import uuid
from datetime import timedelta

from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.identidade.application import recuperacao
from processo_seletivo.identidade.models import DesafioDeAcesso, RecuperacaoDeAcesso
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface.identidade import ESCOPO_PADRAO, permissoes_de
from processo_seletivo.seguranca.domain import Actor
from tests.fixtures.candidato import CPF_MARIA, MARIA, PERFIL_DOCENTE, pdf, registrar

NOVO = "ana.nova@exemplo.test"
PERDIDO = MARIA.email
CPF = "12345678909"
PROVA = RecuperacaoDeAcesso.Prova.REQUERIMENTO_ASSINADO

LUCIA = Actor("lucia.apoio", ESCOPO_PADRAO, permissoes_de(["apoio"]))
PAULO = Actor("paulo.gestor", ESCOPO_PADRAO, permissoes_de(["gestor"]))
GESTORA = Actor("regina.gestora", ESCOPO_PADRAO, permissoes_de(["gestor"]))


def inscricao_enviada(edital, *, subject=MARIA.subject, email=MARIA.email, perfil=PERFIL_DOCENTE):
    """Uma inscrição enviada, gravada direto: o envio pelo comando pede documento e período."""
    inscricao = Inscricao.objects.create(
        id=uuid.uuid4(),
        identity_subject=subject,
        edital=edital,
        profile_id=perfil,
        nome_civil="Maria Silva",
        cpf=CPF_MARIA,
        cpf_normalizado=CPF,
        email=email,
        telefone="(27) 99999-0000",
        created_at=timezone.now(),
    )
    promover(inscricao)
    return inscricao


def promover(inscricao):
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    versao = VersaoConsolidada.objects.filter(edital_id=inscricao.edital_id).latest(
        "materialized_at"
    )
    agora = timezone.now()
    Inscricao.objects.filter(pk=inscricao.pk).update(
        status=Inscricao.Status.SUBMETIDA,
        submitted_at=agora,
        protocolo=f"INS-{uuid.uuid4().hex[:12].upper()}",
        versao_aceita=versao,
        declaracoes_aceitas_em=agora,
    )
    inscricao.refresh_from_db()


def conta_com_inscricao(edital):
    return registrar(MARIA), inscricao_enviada(edital)


def inscrever_noutra_unidade(conta, edital):
    """Uma inscrição começada num Edital de outra unidade. O escopo não muda: nasce outro."""
    processo = edital.processo
    processo.pk, processo._state.adding = uuid.uuid4(), True
    processo.institution_scope, processo.code = "outra-unidade", f"X-{uuid.uuid4().hex[:8]}"
    processo.save(force_insert=True)
    outro = type(edital).objects.get(pk=edital.pk)
    outro.pk, outro._state.adding = uuid.uuid4(), True
    outro.processo, outro.institution_scope, outro.number = processo, "outra-unidade", "99"
    outro.save(force_insert=True)
    return Inscricao.objects.create(
        id=uuid.uuid4(),
        identity_subject=conta.subject,
        edital=outro,
        profile_id=uuid.uuid4(),
        email=conta.credenciais.first().email_canonico,
        created_at=timezone.now(),
    )


def pedir(conta, *, ator=LUCIA, email=NOVO, **campos):
    dados = {
        "prova": PROVA,
        "recebido_em": timezone.now() - timedelta(hours=1),
        "motivo": "Saiu do emprego e perdeu a caixa. Assinatura conferida no validador.",
        **campos,
    }
    if dados["prova"] == PROVA:
        dados.setdefault("requerimento", pdf("requerimento-de-ana.pdf"))
    return recuperacao.pedir(ator, conta, email=email, **dados)


def aprovada(conta, **campos):
    return recuperacao.aprovar(PAULO, pedir(conta, **campos).pk)


# --- O portal, pelo lado de quem entra ------------------------------------------------------------


def codigo_da_caixa(para):
    """O último código que chegou àquele e-mail."""
    dela = [m for m in mail.outbox if m.to == [para] and re.search(r"\b\d{6}\b", m.body)]
    return re.search(r"\b(\d{6})\b", dela[-1].body).group(1)


def provar(client, email):
    """Pede o código e o informa. Cada chamada parte de um pedido novo."""
    DesafioDeAcesso.objects.filter(email_canonico=email).delete()
    client.post(reverse("portal:acesso"), {"email": email})
    return client.post(reverse("portal:acesso-codigo"), {"codigo": codigo_da_caixa(email)})


def confirmar_cpf(client, cpf=CPF):
    return client.post(reverse("portal:acesso-reconciliar"), {"acao": "confirmar", "cpf": cpf})


def dentro(client):
    """A conta em que o navegador está, ou `None`."""
    if client.get(reverse("portal:inscricoes")).status_code != 200:
        return None
    return client.session.get("portal_identidade")


def enderecos(conta):
    return sorted(conta.credenciais.values_list("email_canonico", "principal"))
