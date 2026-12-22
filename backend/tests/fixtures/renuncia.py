"""A renúncia à vaga pelo comando real: a identidade da convocada, o código e a confirmação (208).

**Nenhum atalho pelo modelo**: a renúncia que os testes usam passou pela titularidade, pela
admissão, pela assinatura e pelo código, como a da pessoa. Gravar a linha à mão faria os testes da
comissão passarem sobre um estado que o portal não produz.
"""

from datetime import timedelta

from django.utils import timezone

from processo_seletivo.convocacao.application import registro_da_renuncia
from processo_seletivo.convocacao.application import renuncia as nucleo
from processo_seletivo.identidade.application import desafio
from processo_seletivo.identidade.application.confirmacao import principal_da_conta
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from tests.fixtures.candidato import NASCIMENTO_PADRAO, registrar


def _inscricao(inscricao):
    pk = getattr(inscricao, "pk", inscricao)
    return Inscricao.objects.select_related("edital__processo").get(pk=pk)


def identidade_de(inscricao):
    """A identidade da titular da inscrição, com a credencial já provada."""
    inscricao = _inscricao(inscricao)
    numero = str(inscricao.pk).replace("-", "")
    return IdentidadeDoCandidato(
        inscricao.identity_subject,
        inscricao.nome or "Pessoa Convocada",
        f"{int(numero[:12], 16) % 10**11:011d}",
        inscricao.email or f"{numero[-8:]}@ex.br",
        inscricao.data_nascimento or NASCIMENTO_PADRAO,
    )


def codigo_da_renuncia(inscricao):
    """O código da renúncia **desta** inscrição, como a titular o receberia por e-mail."""
    inscricao = _inscricao(inscricao)
    principal = principal_da_conta(registrar(identidade_de(inscricao)))
    # A espera entre dois envios (60 s) não é o que estes testes medem: o pedido anterior envelhece.
    DesafioDeAcesso.objects.filter(finalidade=nucleo.FINALIDADE, alvo_id=inscricao.pk).update(
        criado_em=timezone.now() - timedelta(minutes=2)
    )
    _recibo, codigo = desafio.solicitar(
        email_canonico=principal.email_canonico,
        finalidade=nucleo.FINALIDADE,
        alvo=inscricao.pk,
    )
    return codigo


def assinatura_de(inscricao, *, agora=None):
    return nucleo.admissao(_inscricao(inscricao), agora=agora or timezone.now()).assinatura


def renunciar(inscricao, *, codigo=None, ciente=True, assinatura=None, chave=None, **extra):
    """O comando inteiro, com o código certo e a assinatura do momento quando não são dados."""
    inscricao = _inscricao(inscricao)
    identidade = extra.pop("identidade", None) or identidade_de(inscricao)
    if codigo is None:
        codigo = codigo_da_renuncia(inscricao)
    return nucleo.renunciar(
        identidade=identidade,
        conta=registrar(identidade),
        inscricao=inscricao,
        codigo=codigo,
        ciente=ciente,
        assinatura=assinatura_de(inscricao) if assinatura is None else assinatura,
        idempotency_key=chave or f"renuncia-{inscricao.pk}",
        **extra,
    )


def renuncia_de(inscricao, **extra):
    """A renúncia confirmada: falha aqui, e não longe, se a confirmação for recusada."""
    desfecho = renunciar(inscricao, **extra)
    assert desfecho.renuncia is not None, desfecho.recusa
    return desfecho.renuncia


def registrar_a_renuncia(actor, renuncia, *, chave="208-registro", **extra):
    return registro_da_renuncia.registrar_renuncia(
        actor=actor,
        processo_id=renuncia.inscricao.edital.processo_id,
        renuncia_id=renuncia.pk,
        idempotency_key=chave,
        correlation_id="teste-208",
        **extra,
    )


def tornar_sem_efeito(
    actor,
    renuncia,
    *,
    chave="208-sem-efeito",
    hipotese="NAO_RECONHECIDA",
    motivo="Motivo.",
    **extra,
):
    return registro_da_renuncia.tornar_sem_efeito(
        actor=actor,
        processo_id=renuncia.inscricao.edital.processo_id,
        renuncia_id=renuncia.pk,
        hipotese=hipotese,
        motivo=motivo,
        idempotency_key=chave,
        correlation_id="teste-208",
        **extra,
    )
