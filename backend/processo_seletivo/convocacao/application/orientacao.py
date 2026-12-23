"""A orientação de atendimento: de onde ela parte, e a gravação no ato de convocar (214, US3).

**Uma linha por ato, e antes das convocações dele** (FR-11874): cada uma a cita no `INSERT`,
porque a tabela não admite alteração. Quem chama já detém a trava do Processo.
"""

from dataclasses import replace
from datetime import datetime

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from processo_seletivo.convocacao.domain import orientacao as dominio
from processo_seletivo.editais.domain.documentos import (
    NA_CONVOCACAO,
    NAO_SE_APLICA,
    aplicabilidade,
)
from processo_seletivo.requerimentos.domain import nomes as requerimento_nomes
from processo_seletivo.requerimentos.domain.disponibilidade import momento_declarado


def pede_por_aqui(versao, inscricoes):
    """Se esta convocação pede algo a **alguma** destas pessoas pelo portal (FR-11881).

    O facultativo também conta: *"você não precisa fazer nada"* ao lado de um convite a enviar se
    desmentiria, e a página já diz sozinha que ele não é obrigatório. Uma consulta, seja qual for o
    número de pessoas.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    conteudo = versao.content or {}
    if momento_declarado(conteudo) == requerimento_nomes.NA_CONVOCACAO:
        return True
    perfis = set(
        Inscricao.objects.filter(id__in=list(inscricoes)).values_list("profile_id", "modality_id")
    )
    return any(
        veredito.situacao != NAO_SE_APLICA
        for perfil, modalidade in perfis
        for veredito in aplicabilidade(
            conteudo,
            profile_id=str(perfil),
            modality_id=None if modalidade is None else str(modalidade),
            momento=NA_CONVOCACAO,
        )
    )


def gravar(
    orientacao, *, edital, perfil_id, versao, vencimento, inscricoes, regulariza, actor, agora
):
    """A linha do ato, ou `None` sem orientação. Levanta a recusa antes de gravar qualquer coisa."""
    from processo_seletivo.convocacao.models import OrientacaoDeAtendimento

    if orientacao is None:
        return None
    conferida = dominio.conferir(
        orientacao,
        vencimento=vencimento,
        pede_por_aqui=pede_por_aqui(versao, inscricoes),
        regulariza=regulariza,
    )
    if conferida is None:
        return None
    return OrientacaoDeAtendimento.objects.create(
        edital=edital,
        perfil_id=perfil_id,
        tipo=conferida.tipo,
        **{campo: getattr(conferida, campo) for campo in dominio.LIMITES},
        inicio=conferida.inicio,
        evento_id=conferida.evento_id or None,
        versao=versao,
        criado_por=str(getattr(actor, "subject", actor)),
        criado_em=agora,
    )


def do_evento(versao, evento_id):
    """`{"rotulo", "local", "inicio"}` do Evento escolhido como prazo, ou `None` (FR-11872)."""
    if not evento_id:
        return None
    for evento in (versao.content or {}).get("schedule") or []:
        if str(evento.get("id")) != str(evento_id):
            continue
        inicio = parse_datetime(evento.get("startAt") or "")
        return {
            "rotulo": evento.get("description") or evento.get("type") or "Evento",
            "local": evento.get("location") or "",
            # Sem segundos, como o campo da tela: com eles, a página devolvida sem mudança nenhuma
            # pareceria outra.
            "inicio": _minuto(inicio) if inicio else None,
        }
    return None


def anterior_do_perfil(edital, perfil_id):
    """A da última convocação do Perfil neste Edital, ou `None` (FR-11873, FR-11884).

    **A da última convocação, e não a última orientação**: se a comissão convocou depois sem dizer
    nada, ela mudou de ideia, e oferecer a de antes ressuscitaria a resposta que ela apagou.
    """
    from processo_seletivo.convocacao.models import Convocacao

    ultima = (
        Convocacao.objects.filter(edital=edital, perfil_id=perfil_id)
        .select_related("orientacao")
        .order_by("-criado_em")
        .first()
    )
    return ultima.orientacao if ultima is not None else None


def de_partida(*, edital, versao, perfil_id, evento_id=""):
    """`(orientacao, anterior, evento)`: o que a página traz antes de alguém escrever.

    O tipo e os textos vêm da última convocação do Perfil, sem as datas; o local e o início, do
    Evento do prazo. Evento sem convocação anterior preenche os campos e **não marca o tipo**: o
    Cronograma diz onde e quando, e não que a pessoa precisa ir.
    """
    anterior = anterior_do_perfil(edital, perfil_id)
    partida = dominio.sem_as_datas(anterior) or dominio.Orientacao()
    # O local da última vez cede ao do Evento de agora: é ele que o Cronograma publica.
    if evento_id and (local := (do_evento(versao, evento_id) or {}).get("local")):
        partida = replace(partida, local=local)
    evento = do_evento(versao, evento_id)
    return com_o_evento(partida, evento), anterior, evento


def com_o_evento(orientacao, evento, *, antes=None):
    """O local e o início do Evento, no lugar dos que ninguém escreveu à mão (FR-11872).

    `antes` é o Evento de quando a página foi mostrada: escolhido outro, o que veio daquele sai, e o
    que a pessoa mudou fica.
    """
    if evento is None and antes is None:
        return orientacao
    vazio = {"local": "", "inicio": None}
    antes, evento = antes or vazio, evento or vazio
    mudancas = {}
    if orientacao.local in ("", antes["local"]):
        mudancas["local"] = evento["local"]
    if orientacao.inicio is None or orientacao.inicio == antes["inicio"]:
        mudancas["inicio"] = evento["inicio"]
    return replace(orientacao, **mudancas)


def difere_do_evento(orientacao, evento):
    """O que o Cronograma publicado diz de outro modo, para a conferência avisar (FR-11872)."""
    if evento is None or orientacao is None or orientacao.tipo != dominio.PRESENCIAL:
        return []
    diferencas = []
    if evento["local"] and orientacao.local.strip() != evento["local"].strip():
        diferencas.append(evento["local"])
    if evento["inicio"] and orientacao.inicio != evento["inicio"]:
        diferencas.append(f"a partir de {evento['inicio']:%d/%m/%Y às %Hh%M}")
    return diferencas


def _minuto(instante: datetime):
    return timezone.localtime(instante).replace(second=0, microsecond=0)


__all__ = [
    "anterior_do_perfil",
    "com_o_evento",
    "de_partida",
    "difere_do_evento",
    "do_evento",
    "gravar",
    "pede_por_aqui",
]
