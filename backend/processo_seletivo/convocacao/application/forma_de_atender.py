"""Como se atende às chamadas, lido das versões que elas citaram (217, D-006).

**Em consultas de número fixo**: uma pela raiz de cada chamada, uma pelas versões e uma pelas
orientações, qualquer que seja o número de convocações (SC-5811). A regra mora em
`convocacao/domain/forma_de_atender.py`; aqui só se junta o que ela lê.
"""

from dataclasses import replace
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils.dateparse import parse_datetime

from processo_seletivo.convocacao.domain import forma_de_atender as dominio
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import orientacao as da_orientacao
from processo_seletivo.convocacao.domain.documentos import OBRIGATORIO
from processo_seletivo.editais.domain.documentos import (
    condicao_de,
    documentos_da_convocacao_do_perfil,
)
from processo_seletivo.publicacoes.domain import vocabulario_da_regra as vocabulario


def do_edital(conteudo, perfil_id):
    """`((obrigatorio, condicional), …)` do que o Edital pede na convocação a alguém deste Perfil.

    É o que se sabe antes de haver pessoa, na conferência, e o que a relação pública pode dizer: o
    título de cada um, ali, revelaria a modalidade dele.
    """
    perfil = dominio.do_perfil(conteudo, perfil_id)
    return tuple(
        (requisito.get("required", True), condicao_de(requisito) is not None)
        for requisito in documentos_da_convocacao_do_perfil(conteudo or {}, perfil)
    )


def por_entregar(leitura):
    """Os mesmos pares, do que falta **a esta pessoa**: o aproveitado da inscrição já chegou."""
    return tuple(
        (lido.item.situacao == OBRIGATORIO, lido.condicional)
        for lido in leitura.pedidos
        if lido.estado in (nomes.ITEM_A_APRESENTAR, nomes.ITEM_PENDENTE)
    )


def do_ato(versao, *, perfil_id, regulariza, vencimento, orientacao=None):
    """O atendimento de uma chamada que ainda não existe: o da conferência."""
    conteudo = versao.content or {}
    return dominio.efetivo(
        da_raiz=conteudo,
        vigente=conteudo,
        perfil_id=perfil_id,
        regulariza=regulariza,
        vencimento=vencimento,
        orientacao=orientacao,
        documentos=do_edital(conteudo, perfil_id),
    )


def das_convocacoes(convocacoes, *, raizes=None, leituras=None, versoes=None):
    """`{id da convocação: Atendimento}`.

    `leituras` são as documentais por raiz, de quem vai mostrar a cada pessoa o que **ela** leva;
    sem elas, o que o Edital pede ao Perfil. `versoes`, `{id: VersaoConsolidada}`, as que quem chama
    já leu.
    """
    from processo_seletivo.convocacao.application.documentos import raizes_das
    from processo_seletivo.convocacao.models import OrientacaoDeAtendimento
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    convocacoes = list(convocacoes)
    if not convocacoes:
        return {}
    raizes = raizes if raizes is not None else raizes_das(convocacoes)
    versoes = dict(versoes or {})
    citadas = {v for c in convocacoes for v in (c.versao_id, raizes[c.id].versao_id)}
    versoes.update(VersaoConsolidada.objects.in_bulk(citadas - set(versoes)))
    por_ler = {
        c.orientacao_id
        for c in convocacoes
        if c.orientacao_id and "orientacao" not in c._state.fields_cache
    }
    orientacoes = OrientacaoDeAtendimento.objects.in_bulk(por_ler) if por_ler else {}
    resultado = {}
    for convocacao in convocacoes:
        raiz = raizes[convocacao.id]
        da_raiz = versoes[raiz.versao_id].content or {}
        lido = dominio.efetivo(
            da_raiz=da_raiz,
            vigente=versoes[convocacao.versao_id].content or {},
            perfil_id=convocacao.perfil_id,
            regulariza=raiz.especie == nomes.PARA_REGULARIZAR,
            vencimento=convocacao.vencimento,
            orientacao=(
                orientacoes[convocacao.orientacao_id]
                if convocacao.orientacao_id in orientacoes
                else convocacao.orientacao
            )
            if convocacao.orientacao_id
            else None,
            documentos=(
                por_entregar(leituras[raiz.id])
                if leituras is not None
                else do_edital(da_raiz, convocacao.perfil_id)
            ),
        )
        entregue = leituras is not None and leituras[raiz.id].entrega_registrada
        resultado[convocacao.id] = replace(lido, entregue=entregue)
    return resultado


def da_convocacao(convocacao, *, leitura=None):
    from processo_seletivo.convocacao.application.documentos import raizes_das

    raizes = raizes_das([convocacao])
    leituras = {raizes[convocacao.id].id: leitura} if leitura is not None else None
    return das_convocacoes([convocacao], raizes=raizes, leituras=leituras)[convocacao.id]


def da_correcao(corrigida, versao, *, vencimento, orientacao):
    """O que a página passará a dizer se `corrigida` for corrigida agora, com esta orientação."""
    from processo_seletivo.convocacao.application.documentos import leitura_da_chamada, raizes_das

    raiz = raizes_das([corrigida])[corrigida.id]
    leitura = leitura_da_chamada(corrigida)
    lido = dominio.efetivo(
        da_raiz=raiz.versao.content or {},
        vigente=versao.content or {},
        perfil_id=corrigida.perfil_id,
        regulariza=raiz.especie == nomes.PARA_REGULARIZAR,
        vencimento=vencimento,
        orientacao=orientacao,
        documentos=por_entregar(leitura),
    )
    return replace(lido, entregue=leitura.entrega_registrada)


def previa_do_edital(snapshot, perfil):
    """O que a pessoa convocada lerá, pelas respostas do rascunho, ou `""` sem elas (FR-12008).

    Com o prazo da convocação igual ao fim do Evento, que é o caso que o Edital descreve.
    """
    forma = perfil.get("callAttendance")
    if forma == vocabulario.ATENDE_PELO_GPS:
        pedidos = [
            r.get("name") or "" for r in documentos_da_convocacao_do_perfil(snapshot, perfil)
        ]
        if (snapshot.get("matriculationRequest") or {}).get("moment") == "AT_CALL":
            pedidos.append("Requerimento de Matrícula")
        return f"Enviar pela área do candidato: {'; '.join(pedidos)}." if pedidos else ""
    if forma == vocabulario.A_COMISSAO_DIZ:
        return "O que a comissão escrever em cada convocação."
    evento = vocabulario.evento_do_atendimento(perfil, snapshot.get("schedule")) or {}
    vencimento = parse_datetime(str(evento.get("endAt") or ""))
    lido = dominio.efetivo(
        da_raiz=snapshot,
        vigente=snapshot,
        perfil_id=perfil.get("id"),
        vencimento=vencimento,
        documentos=do_edital(snapshot, perfil.get("id")),
    )
    if lido.orientacao is None:
        return ""
    linhas = da_orientacao.linhas(
        lido.orientacao, vencimento=vencimento, fuso=ZoneInfo(settings.TIME_ZONE)
    )
    return " ".join(
        [
            f"{da_orientacao.titulo(lido.orientacao)}.",
            *(f"{rotulo}: {texto.rstrip('.')}." for rotulo, texto in linhas),
        ]
    )


__all__ = [
    "da_convocacao",
    "da_correcao",
    "das_convocacoes",
    "do_ato",
    "do_edital",
    "por_entregar",
    "previa_do_edital",
]
