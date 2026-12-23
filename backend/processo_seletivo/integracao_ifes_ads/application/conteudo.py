"""O corpo de cada evento, montado no momento da tentativa e nunca guardado (210, FR-11408,
FR-11413).

**Montar na hora, e não na descoberta**, por duas razões. A primeira é que nada fica gravado: o CPF
e os e-mails existem só na memória desta execução. A segunda é que o candidato que confirma um
e-mail depois de se inscrever, e antes de o evento ser entregue, chega ao ifes-ads com ele (spec,
casos-limite).

**Só os campos do contrato** (FR-11408, FR-11410). Dado pessoal, só no evento da inscrição, e só o
CPF e os e-mails (FR-11409). Nome, nascimento, telefone, modalidade, documentos, respostas,
pontuação, motivo de cancelamento e fundamento de desfecho não passam por aqui.

**O retrato do Edital sai do conteúdo publicado, e não da coluna** (D-004): o título da coluna pode
estar em elaboração numa revisão posterior, e o que o candidato viu foi o publicado.
"""

import re

from django.utils import timezone

from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity
from processo_seletivo.inscricoes.models import CancelamentoDaInscricao, Inscricao
from processo_seletivo.integracao_ifes_ads.application.descoberta import OPERACOES_DO_EDITAL
from processo_seletivo.integracao_ifes_ads.domain import emails, nomes
from processo_seletivo.integracao_ifes_ads.domain.desfecho import (
    EspecieSemCorrespondencia,
    resultado_e_motivo,
)
from processo_seletivo.processos.models import AtoAdministrativo
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

VERSAO_DO_CONTRATO = 1
_CPF = re.compile(r"\d{11}")


class ConteudoNaoMontado(Exception):
    """O GPS não tem o dado que o contrato exige. `motivo` é um código, e nunca o dado."""

    def __init__(self, motivo):
        super().__init__(motivo)
        self.motivo = motivo


def _origem(modelo, pk, **relacionados):
    try:
        return modelo.objects.select_related(*relacionados.get("com", ())).get(pk=pk)
    except modelo.DoesNotExist:
        raise ConteudoNaoMontado("origem_ausente") from None


def _vigente(edital_id, instante):
    """A versão vigente no instante, pela regra de `publicacoes`: a mais recente que já valia."""
    versao = (
        VersaoConsolidada.objects.filter(edital_id=edital_id, valid_from__lte=instante)
        .select_related("source_publication")
        .order_by("-valid_from", "-materialized_at")
        .first()
    )
    if versao is None:
        raise ConteudoNaoMontado("edital_sem_versao")
    return versao


def retrato(versao, situacao):
    """O Edital como publicado nesta versão (D-004)."""
    conteudo = versao.content or {}
    numero = str(conteudo.get("number") or "").strip()
    ano = conteudo.get("year")
    titulo = str(conteudo.get("title") or "").strip()
    if not numero or not isinstance(ano, int) or isinstance(ano, bool) or not titulo:
        raise ConteudoNaoMontado("edital_sem_identificacao")
    return {
        "id": str(versao.edital_id),
        "numero": numero,
        "ano": ano,
        "titulo": titulo,
        "unidade": (versao.source_publication.unidade_nome or "").strip(),
        "situacao": situacao,
    }


def _nome_do_perfil(versao, perfil_id):
    for perfil in versao.content.get("profiles") or []:
        if str(perfil.get("id")) == str(perfil_id):
            nome = str(perfil.get("name") or "").strip()
            if nome:
                return nome
    raise ConteudoNaoMontado("perfil_ausente")


def emails_da_titular(inscricao):
    """O principal da conta, o da inscrição e os demais confirmados (FR-11409).

    A identidade sem credencial (criada por reconciliação) leva só o da inscrição, se houver.
    """
    identidade = CandidateIdentity.objects.filter(subject=inscricao.identity_subject).first()
    credenciais = (
        list(
            CandidateEmail.objects.filter(identidade=identidade)
            .order_by("-principal", "created_at", "email_canonico")
            .values_list("email_canonico", "principal")
        )
        if identidade
        else []
    )
    principal = next((email for email, e_principal in credenciais if e_principal), "")
    demais = [email for email, e_principal in credenciais if not e_principal]
    return emails.lista(principal=principal, da_inscricao=inscricao.email, demais=demais)


def _edital_atualizado(evento):
    if evento.tipo_origem == nomes.VERSAO_CONSOLIDADA:
        versao = _origem(VersaoConsolidada, evento.origem_id, com=("source_publication",))
        return {"edital": retrato(versao, nomes.PUBLICADO)}
    ato = _origem(AtoAdministrativo, evento.origem_id)
    versao = _vigente(ato.aggregate_id, ato.occurred_at)
    return {"edital": retrato(versao, OPERACOES_DO_EDITAL[ato.operation])}


def _inscricao_enviada(evento):
    inscricao = _origem(Inscricao, evento.origem_id)
    # A versão que a pessoa aceitou no envio é a exata; a vigente no envio é o caminho de quem
    # se inscreveu antes de a aceitação ser gravada.
    if inscricao.versao_aceita_id:
        versao = _origem(VersaoConsolidada, inscricao.versao_aceita_id, com=("source_publication",))
    else:
        versao = _vigente(inscricao.edital_id, inscricao.submitted_at)
    if not _CPF.fullmatch(inscricao.cpf_normalizado or ""):
        raise ConteudoNaoMontado("cpf_ausente")
    return {
        "inscricao": {
            "id": str(inscricao.id),
            "perfil": {
                "id": str(inscricao.profile_id),
                "nome": _nome_do_perfil(versao, inscricao.profile_id),
            },
        },
        "edital": retrato(versao, nomes.PUBLICADO),
        "candidato": {"cpf": inscricao.cpf_normalizado, "emails": emails_da_titular(inscricao)},
    }


def _inscricao_cancelada(evento):
    cancelamento = _origem(CancelamentoDaInscricao, evento.origem_id)
    return {"inscricao": {"id": str(cancelamento.inscricao_id)}}


def _convocada(evento):
    convocacao = _origem(Convocacao, evento.origem_id)
    return {
        "inscricao": {"id": str(convocacao.inscricao_id)},
        "convocacao": {"id": str(convocacao.id)},
    }


def _desfecho(evento):
    desfecho = _origem(DesfechoDaConvocacao, evento.origem_id, com=("convocacao",))
    try:
        resultado, motivo = resultado_e_motivo(desfecho.especie)
    except EspecieSemCorrespondencia:
        raise ConteudoNaoMontado("especie_de_desfecho_desconhecida") from None
    return {
        "inscricao": {"id": str(desfecho.convocacao.inscricao_id)},
        "desfecho": {
            "id": str(desfecho.id),
            "convocacao_id": str(desfecho.convocacao_id),
            "desfecho_anterior_id": (
                str(desfecho.desfecho_anterior_id) if desfecho.desfecho_anterior_id else None
            ),
            "resultado": resultado,
            "motivo": motivo,
        },
    }


_POR_TIPO = {
    nomes.EDITAL_ATUALIZADO: _edital_atualizado,
    nomes.INSCRICAO_ENVIADA: _inscricao_enviada,
    nomes.INSCRICAO_CANCELADA: _inscricao_cancelada,
    nomes.CONVOCADA: _convocada,
    nomes.DESFECHO_DA_CONVOCACAO: _desfecho,
}


def montar(evento):
    """O corpo do contrato v1 para este evento, ou `ConteudoNaoMontado`."""
    return {
        "versao": VERSAO_DO_CONTRATO,
        "id_evento": str(evento.id_evento),
        "tipo": evento.tipo,
        "ocorrido_em": timezone.localtime(evento.ocorrido_em).isoformat(),
        **_POR_TIPO[evento.tipo](evento),
    }


__all__ = ["ConteudoNaoMontado", "VERSAO_DO_CONTRATO", "emails_da_titular", "montar", "retrato"]
