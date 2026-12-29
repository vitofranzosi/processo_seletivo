"""O código de referência que a pessoa citou (236, FR-13830 a FR-13832)."""

from dataclasses import dataclass
from datetime import timedelta

from django.utils import timezone

from processo_seletivo.apoio.application import procura
from processo_seletivo.apoio.domain import frases, nomes
from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.application.suspensao import (
    fechamento_do_rascunho,
    suspensao_aberta,
)
from processo_seletivo.inscricoes.domain.periodo import periodo_de_inscricoes
from processo_seletivo.inscricoes.models import Inscricao

#: Os atos que se repetem enquanto as inscrições estão abertas.
DA_INSCRICAO = (
    nomes.ABRIR_INSCRICAO,
    nomes.ANEXAR_DOCUMENTO,
    nomes.REMOVER_DOCUMENTO,
    nomes.ENVIAR_INSCRICAO,
)


@dataclass(frozen=True)
class Falha:
    codigo: str
    quando: object
    ato: str
    motivo: str
    correlacao: str
    #: A página que falhou, pelo nome da rota: só diz algo à infraestrutura.
    pagina: str = ""
    edital: object = None
    fim_das_inscricoes: object = None
    #: Tentar de novo ainda adianta: o ato era da inscrição, e ela está sendo recebida agora.
    ainda_da_tempo: bool = False
    #: A conta, só para quem a alcança.
    conta: object = None
    pessoa_fora_do_alcance: bool = False
    inscricao: object = None
    situacao: str = ""
    mais_pessoas: int = 0
    mais_vezes: int = 0


def ler(ator, codigo):
    """A `Falha`, ou `None`: inexistente, vencido ou de outra unidade são a mesma coisa."""
    registro = (
        TentativaNaoConcluida.objects.filter(referencia=codigo)
        .select_related("edital")
        .order_by("-ocorrida_em")
        .first()
    )
    if registro is None:
        return None
    if registro.edital_id and registro.edital.institution_scope != ator.institution_scope:
        return None
    conta, fora = _quem(ator, registro)
    inscricao = _inscricao(ator, registro, conta)
    pessoas, vezes = _na_mesma_hora(registro)
    periodo = _periodo(registro.edital_id)
    return Falha(
        codigo=registro.referencia,
        quando=registro.ocorrida_em,
        ato=nomes.ATOS[registro.ato],
        motivo=frases.motivo(registro.motivo),
        correlacao=registro.correlacao,
        pagina=registro.detalhe.get("pagina", ""),
        edital=registro.edital if registro.edital_id else None,
        fim_das_inscricoes=periodo.fim if periodo else None,
        ainda_da_tempo=_ainda_da_tempo(registro, periodo, inscricao),
        conta=conta,
        pessoa_fora_do_alcance=fora,
        inscricao=inscricao,
        situacao=frases.SITUACOES[inscricao.status].capitalize() if inscricao else "",
        mais_pessoas=pessoas,
        mais_vezes=vezes,
    )


def _quem(ator, registro):
    """`(conta, fora do alcance)`. Falha da gestão ou de quem não entrou não traz pessoa (235)."""
    conta = CandidateIdentity.objects.filter(subject=registro.pessoa).first()
    if not registro.pessoa or conta is None:
        return None, False
    try:
        return procura.conta_ao_alcance(ator, conta.pk), False
    except procura.DomainError:
        return None, True


def _inscricao(ator, registro, conta):
    """A inscrição da falha, ou a que a pessoa tem hoje no mesmo Edital."""
    if conta is None:
        return None
    dela = procura.inscricoes_da_unidade(ator).filter(identity_subject=conta.subject)
    if registro.inscricao_id:
        return dela.filter(pk=registro.inscricao_id).first()
    if registro.edital_id:
        return (
            dela.filter(edital=registro.edital_id)
            .exclude(status=Inscricao.Status.CANCELADA)
            .first()
        )
    return None


def _periodo(edital_id):
    from processo_seletivo.publicacoes.application.selectors import versoes_vigentes

    versao = versoes_vigentes(edital_ids=[edital_id]).get(edital_id) if edital_id else None
    if versao is None:
        return None
    return periodo_de_inscricoes(
        versao.content, timezone.now(), suspensao=suspensao_aberta(edital_id)
    )


def _ainda_da_tempo(registro, periodo, inscricao):
    if periodo is None or registro.ato not in DA_INSCRICAO:
        return False
    if inscricao is not None and inscricao.status != Inscricao.Status.RASCUNHO:
        return False
    return fechamento_do_rascunho(registro.edital, periodo) is None


def _na_mesma_hora(registro):
    """Quantas **outras** pessoas, e quantas vezes, no mesmo ato e a meia hora desta."""
    meia_hora = timedelta(minutes=30)
    iguais = TentativaNaoConcluida.objects.filter(
        natureza=nomes.FALHA,
        ato=registro.ato,
        ocorrida_em__range=(registro.ocorrida_em - meia_hora, registro.ocorrida_em + meia_hora),
    ).exclude(pk=registro.pk)
    if registro.ato == nomes.PAGINA:
        iguais = iguais.filter(detalhe__pagina=registro.detalhe.get("pagina", ""))
    vizinhas = list(iguais.values_list("pessoa", flat=True))
    return len({p for p in vizinhas if p and p != registro.pessoa}), len(vizinhas)


__all__ = ["Falha", "ler"]
