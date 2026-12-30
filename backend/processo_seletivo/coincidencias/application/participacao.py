"""Porta única para todo ato que publica ou concede vantagem (182, FR-8452 a FR-8455)."""

import secrets
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from django.db.models import Exists, OuterRef, QuerySet
from django.utils.dateparse import parse_datetime

from processo_seletivo.coincidencias.models import (
    CasoDeCpfCoincidente,
    DecisaoDeCpfCoincidente,
    EfeitoDaInscricao,
    ManifestacaoDoCaso,
)
from processo_seletivo.inscricoes.domain.periodo import (
    ENCERRADO,
    NAO_DESIGNADO,
    periodo_de_inscricoes,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.canonical import canonical_sha256
from processo_seletivo.shared.leitura_unica import uma_vez


@dataclass(frozen=True)
class AfericaoDaParticipacao:
    inscricoes_do_recorte: tuple[UUID, ...]
    inscricoes_efetivas: tuple[UUID, ...]
    inscricoes_substituidas: tuple[UUID, ...]
    inscricoes_sem_efeito: tuple[UUID, ...]
    decisoes_aplicadas: tuple[UUID, ...]
    casos_pendentes: tuple[UUID, ...]
    assinatura: str
    # **O período de inscrições terminou?** (193, FR-9540). Fica fora da assinatura: não muda
    # quais inscrições são efetivas, só se o recorte pode ser consumido. Enquanto o período corre,
    # pode chegar a inscrição que abre ou reabre um caso, e o universo não está fechado.
    periodo_encerrado: bool = True


def _ordenados(valores):
    return tuple(sorted(valores, key=str))


def caso_dissolvido(universo) -> bool:
    """O universo vigente do caso tem menos de duas identidades de acesso (190, FR-9226, D-012).

    Derivado, e não gravado: o estado do caso já é lido dos atos (FR-8422), e o universo já é o das
    inscrições enviadas — a cancelada sai dele sem que nada precise lembrá-la.
    """
    return len({inscricao.identity_subject for inscricao in universo}) < 2


def exigir_caso_vigente(universo):
    """Recusa todo ato novo num caso dissolvido (190, FR-9226).

    Sem coincidência não há o que instruir nem decidir, e a decisão que se gravasse sobre uma
    identidade só valeria para um caso que não existe. O que já foi registrado fica como está; se
    outra inscrição com o mesmo CPF for enviada, o universo volta a ter duas identidades e a recusa
    deixa de valer sozinha, sem ato de reabertura.
    """
    if caso_dissolvido(universo):
        raise DomainError(
            "case_dissolved",
            "Este caso foi dissolvido: restou uma só identidade com este CPF, e não há "
            "coincidência a analisar. Nada mais se registra nele enquanto outra inscrição com o "
            "mesmo CPF não for enviada.",
            409,
        )


def assinatura_do_universo(inscricoes) -> str:
    """Assina a composição sem incluir CPF, nome ou e-mail."""
    linhas = sorted(
        (
            str(inscricao.id),
            inscricao.identity_subject,
            str(inscricao.profile_id),
            inscricao.submitted_at.isoformat(),
            inscricao.protocolo,
        )
        for inscricao in inscricoes
    )
    return canonical_sha256(linhas)


def _regra_que_afeta_efeitos(conteudo):
    """O que, na norma, muda os efeitos da decisão: o teto do Edital (182, FR-8443).

    **Só o teto, desde a `193`.** A `182` comparava também a `effectiveRegistrationRule` da regra
    do Edital; a regra deixou de existir (FR-9500), e a versão nova a tem nula. Comparada, a
    decisão tomada sob uma versão antiga seria lida como obsoleta para sempre.
    """
    return {"maxInscricoesPorCandidato": conteudo.get("maxInscricoesPorCandidato")}


def _fim_legado_da_revisao(conteudo):
    """O fim do Evento de revisão da regra da `182`, no conteúdo que o trouxer; senão `None`."""
    regra = conteudo.get("coincidentCpfRule") or {}
    evento_id = regra.get("reviewEventId")
    if not evento_id:
        return None
    evento = next(
        (
            item
            for item in conteudo.get("schedule") or []
            if isinstance(item, dict) and item.get("id") == evento_id
        ),
        None,
    )
    return parse_datetime(evento["endAt"]) if evento and evento.get("endAt") else None


def limite_do_pedido_de_revisao(decisao):
    """Até quando um pedido de revisão reabre esta decisão: `None` é sem limite (193, FR-9531).

    **A decisão tomada sob a regra da `182` guarda o prazo de revisão que o Edital publicou**
    (revisão do #625). Ali, o pedido registrado depois do fim do Evento de revisão era tardio e não
    suspendia a decisão — a comissão o registrava sabendo disso. Contá-lo agora reabriria, no
    deploy, casos que já liberavam o Edital, e as Etapas em curso parariam. A decisão sob a versão
    sem a regra (toda decisão nova de Edital publicado depois da `193`) não tem limite. O Evento de
    revisão sem término também não: é o defeito do #620, e não um prazo.
    """
    return _fim_legado_da_revisao(elevar(decisao.versao_consolidada.content))


def pedido_reabre(recebida_em, decisao, limite) -> bool:
    """O pedido de revisão recebido em `recebida_em` devolve o caso à pendência?"""
    return recebida_em > decisao.decidida_em and (limite is None or recebida_em <= limite)


def revisao_pendente(caso, decisao) -> bool:
    """Há pedido de revisão registrado depois da decisão vigente? (193, FR-9531, D-001)

    Sem prazo de revisão, a data do pedido não o torna tardio: registrado, ele devolve o caso à
    pendência até a decisão sucessora. A manifestação recebida antes da decisão já foi considerada
    por ela, e não reabre nada. A exceção é a decisão sob a regra da `182`, que guarda o prazo
    publicado (`limite_do_pedido_de_revisao`).
    """
    filtro = {
        "caso": caso,
        "natureza": ManifestacaoDoCaso.Natureza.REVISAO,
        "recebida_em__gt": decisao.decidida_em,
    }
    limite = limite_do_pedido_de_revisao(decisao)
    if limite is not None:
        filtro["recebida_em__lte"] = limite
    return ManifestacaoDoCaso.objects.filter(**filtro).exists()


def _decisao_vigente_e_completa(caso, universo, versao, conteudo, instante):
    decisao = (
        DecisaoDeCpfCoincidente.objects.filter(caso=caso, sucessora__isnull=True)
        .select_related("versao_consolidada")
        .prefetch_related("conclusoes", "efeitos")
        .first()
    )
    if decisao is None or decisao.assinatura_do_universo != assinatura_do_universo(universo):
        return None
    ids = {inscricao.id for inscricao in universo}
    sujeitos = {inscricao.identity_subject for inscricao in universo}
    if set(decisao.efeitos.values_list("inscricao_id", flat=True)) != ids:
        return None
    if set(decisao.conclusoes.values_list("identity_subject", flat=True)) != sujeitos:
        return None
    norma_da_decisao = elevar(decisao.versao_consolidada.content)
    if _regra_que_afeta_efeitos(norma_da_decisao) != _regra_que_afeta_efeitos(conteudo):
        return None
    # **A decisão vale na confirmação** (193, FR-9530). A `182` só a aplicava depois do fim do
    # Evento de revisão, e o Evento sem término travou as Etapas do 101/2026 da homologação.
    if revisao_pendente(caso, decisao):
        return None
    return decisao


def aferir(
    *,
    edital_id,
    instante: datetime,
    inscricoes: QuerySet | None = None,
    perfil_ids=None,
    modalidade_ids=None,
    versao=None,
    conteudo=None,
) -> AfericaoDaParticipacao:
    versao = versao or effective_version(edital_id=edital_id, at=instante)
    conteudo = elevar(versao.content) if conteudo is None else conteudo
    consulta = inscricoes if inscricoes is not None else Inscricao.objects.all()
    consulta = consulta.filter(edital_id=edital_id, status=Inscricao.Status.SUBMETIDA)
    if perfil_ids is not None:
        consulta = consulta.filter(profile_id__in=perfil_ids)
    if modalidade_ids is not None:
        consulta = consulta.filter(modality_id__in=modalidade_ids)
    # **Só o id, o CPF e se há caso, numa consulta** (revisão do #625). A porta corre em todo
    # Edital desde a `193`: o objeto inteiro de cada inscrição era custo sem leitor, e a busca dos
    # casos, uma consulta a mais por recorte mesmo no Edital sem coincidência nenhuma — o comum.
    com_caso = CasoDeCpfCoincidente.objects.filter(
        edital_id=OuterRef("edital_id"), cpf_normalizado=OuterRef("cpf_normalizado")
    )
    recorte = list(
        consulta.order_by("id")
        .annotate(_tem_caso_de_cpf=Exists(com_caso))
        .values_list("id", "cpf_normalizado", "_tem_caso_de_cpf")
    )
    ids_do_recorte = {identidade for identidade, _, _ in recorte}

    efetivas = set(ids_do_recorte)
    substituidas = set()
    sem_efeito = set()
    decisoes = set()
    pendentes = set()
    # **Todo Edital, com ou sem a regra da `182` no conteúdo** (193, FR-9500, FR-9510).
    cpfs = {cpf for _, cpf, tem_caso in recorte if tem_caso}
    if cpfs:
        casos = CasoDeCpfCoincidente.objects.filter(edital_id=edital_id, cpf_normalizado__in=cpfs)
        for caso in casos:
            universo = list(
                Inscricao.objects.filter(
                    edital_id=edital_id,
                    status=Inscricao.Status.SUBMETIDA,
                    cpf_normalizado=caso.cpf_normalizado,
                ).order_by("id")
            )
            ids_do_caso_no_recorte = {item.id for item in universo} & ids_do_recorte
            if not ids_do_caso_no_recorte:
                continue
            if caso_dissolvido(universo):
                # **O caso dissolvido não pende** (190, FR-9226). Uma das identidades cancelou a
                # inscrição dentro do prazo, e o que sobrou é uma identidade só: não há mais
                # coincidência a decidir. Sem isto, o caso ficava pendente para sempre e travava,
                # por esta porta, todo ato do Edital.
                continue
            decisao = _decisao_vigente_e_completa(caso, universo, versao, conteudo, instante)
            if decisao is None:
                pendentes.add(caso.id)
                efetivas.difference_update(ids_do_caso_no_recorte)
                continue
            decisoes.add(decisao.id)
            efeitos = decisao.efeitos.filter(inscricao_id__in=ids_do_caso_no_recorte)
            efetivas.difference_update(ids_do_caso_no_recorte)
            efetivas.update(
                efeitos.filter(efeito=EfeitoDaInscricao.Efeito.EFETIVA).values_list(
                    "inscricao_id", flat=True
                )
            )
            substituidas.update(
                efeitos.filter(
                    efeito=EfeitoDaInscricao.Efeito.SUBSTITUIDA_POR_ENVIO_POSTERIOR
                ).values_list("inscricao_id", flat=True)
            )
            sem_efeito.update(
                efeitos.filter(
                    efeito=EfeitoDaInscricao.Efeito.SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL
                ).values_list("inscricao_id", flat=True)
            )

    recorte_ordenado = _ordenados(ids_do_recorte)
    efetivas_ordenadas = _ordenados(efetivas)
    substituidas_ordenadas = _ordenados(substituidas)
    sem_efeito_ordenadas = _ordenados(sem_efeito)
    decisoes_ordenadas = _ordenados(decisoes)
    pendentes_ordenados = _ordenados(pendentes)
    assinatura = canonical_sha256(
        {
            "edital": str(edital_id),
            "versao": str(versao.id),
            "recorte": recorte_ordenado,
            "efetivas": efetivas_ordenadas,
            "substituidas": substituidas_ordenadas,
            "sem_efeito": sem_efeito_ordenadas,
            "decisoes": decisoes_ordenadas,
            "pendentes": pendentes_ordenados,
        }
    )
    return AfericaoDaParticipacao(
        recorte_ordenado,
        efetivas_ordenadas,
        substituidas_ordenadas,
        sem_efeito_ordenadas,
        decisoes_ordenadas,
        pendentes_ordenados,
        assinatura,
        # Sem a suspensão (194), e sem custo: suspenso, como aberto, não está encerrado, e o término
        # que passa com a suspensão aberta encerra igual (`QE-2` da 194). A resposta é a mesma.
        periodo_encerrado=periodo_de_inscricoes(conteudo, instante, suspensao=None).estado
        in (ENCERRADO, NAO_DESIGNADO),
    )


#: O código da recusa por caso pendente. Nomeado porque a leitura o reconhece: o andamento do
#: Edital converte esta recusa, e só ela, na espera da Etapa, em vez de perder o Centro inteiro.
CASO_PENDENTE = "coincidencia_de_cpf_pendente"
#: A recusa pelo período de inscrições ainda aberto (193, FR-9540). Nomeada pelo mesmo motivo: o
#: andamento a lê como espera, e não como defeito.
PERIODO_ABERTO = "periodo_de_inscricoes_aberto"


def exigir_estavel(
    afericao: AfericaoDaParticipacao, *, operacao: str, ator=None, exigir_periodo=True
):
    """Recusa o recorte instável: primeiro o período aberto, depois os casos (193, FR-9541).

    `exigir_periodo=False` é para quem já espera o fim do período com recusa própria — a
    distribuição e o sorteio, que dizem até quando e oferecem o resto da tela. A porta não os
    antecipa com uma frase mais pobre; a condição é a mesma, e eles a conferem antes.
    """
    if exigir_periodo and not afericao.periodo_encerrado:
        raise DomainError(
            PERIODO_ABERTO,
            f"A operação {operacao} aguarda o fim do período de inscrições.",
            409,
        )
    if afericao.casos_pendentes:
        quantidade = len(afericao.casos_pendentes)
        raise DomainError(
            CASO_PENDENTE,
            f"A operação {operacao} aguarda a conclusão institucional de "
            f"{quantidade} pendência(s). "
            "A comissão deve acessar a fila de coincidências de CPF deste Edital.",
            409,
        )


def inscricoes_efetivas(queryset, afericao: AfericaoDaParticipacao):
    return queryset.filter(pk__in=afericao.inscricoes_efetivas)


def confirmar_com_assinatura(assinatura_da_previa: str, afericao: AfericaoDaParticipacao):
    if not secrets.compare_digest(assinatura_da_previa or "", afericao.assinatura):
        raise DomainError(
            "participacao_obsoleta",
            "A participação mudou desde a prévia. Gere uma nova prévia antes de confirmar.",
            409,
        )


def aferir_e_exigir(
    *,
    edital,
    instante,
    operacao,
    inscricoes=None,
    perfil_ids=None,
    modalidade_ids=None,
    ator=None,
    cadeia=None,
    corrige_cadeia=False,
    versao=None,
    conteudo=None,
    exigir_periodo=True,
):
    """Atalho dos consumidores: uma aferição, uma recusa e o queryset efetivo."""
    afericao = aferir(
        edital_id=edital.id,
        instante=instante,
        inscricoes=inscricoes,
        perfil_ids=perfil_ids,
        modalidade_ids=modalidade_ids,
        versao=versao,
        conteudo=conteudo,
    )
    exigir_estavel(afericao, operacao=operacao, ator=ator, exigir_periodo=exigir_periodo)
    if cadeia is not None:
        from processo_seletivo.coincidencias.application.divergencias import (
            exigir_cadeias_corrigidas,
        )

        exigir_cadeias_corrigidas(
            edital,
            instante=instante,
            cadeia=cadeia,
            corrige_cadeia=corrige_cadeia,
            substituidas=(
                *afericao.inscricoes_substituidas,
                *afericao.inscricoes_sem_efeito,
            ),
        )
    consulta = inscricoes if inscricoes is not None else Inscricao.objects.all()
    return afericao, inscricoes_efetivas(consulta, afericao)


def exigir_inscricao_efetiva(
    *,
    inscricao,
    instante,
    operacao,
    ator=None,
    cadeia=None,
    corrige_cadeia=False,
    exigir_periodo=True,
):
    afericao, _ = aferir_e_exigir(
        edital=inscricao.edital,
        instante=instante,
        operacao=operacao,
        inscricoes=Inscricao.objects.filter(pk=inscricao.pk),
        ator=ator,
        cadeia=cadeia,
        corrige_cadeia=corrige_cadeia,
        exigir_periodo=exigir_periodo,
    )
    if inscricao.pk not in afericao.inscricoes_efetivas:
        if inscricao.pk in afericao.inscricoes_sem_efeito:
            raise DomainError(
                "inscricao_sem_efeito_identificacao_incompativel",
                (
                    "Esta inscrição não produz efeitos porque a identificação foi julgada "
                    "incompatível com o CPF."
                ),
                409,
            )
        raise DomainError(
            "inscricao_substituida_por_envio_posterior",
            "Esta inscrição foi substituída por envio posterior para os atos do certame.",
            409,
        )
    return afericao


def exigir_inscricoes_efetivas(
    *, edital, inscricao_ids, instante, operacao, ator=None, cadeia=None, corrige_cadeia=False
):
    ids = {UUID(str(item)) for item in inscricao_ids}
    afericao, _ = aferir_e_exigir(
        edital=edital,
        instante=instante,
        operacao=operacao,
        inscricoes=Inscricao.objects.filter(pk__in=ids),
        ator=ator,
        cadeia=cadeia,
        corrige_cadeia=corrige_cadeia,
    )
    if not ids.issubset(set(afericao.inscricoes_efetivas)):
        if ids & set(afericao.inscricoes_sem_efeito):
            raise DomainError(
                "inscricao_sem_efeito_identificacao_incompativel",
                "A seleção contém inscrição sem efeito por incompatibilidade de identificação.",
                409,
            )
        raise DomainError(
            "inscricao_substituida_por_envio_posterior",
            "A seleção contém inscrição substituída por envio posterior.",
            409,
        )
    return afericao


def perdeu_o_efeito(inscricao) -> bool:
    """A decisão vigente sobre o CPF tirou o efeito desta inscrição (182).

    **Leitura para a oferta, e não guarda**: a tela não oferece o ato que `exigir_inscricao_efetiva`
    recusaria. O caso pendente de decisão não entra: ali o prazo da pessoa corre, e esconder o ato
    a faria perdê-lo sem saber.
    """
    lido = efeito_da_inscricao(inscricao)
    return lido is not None and lido["sem_efeito"]


@uma_vez
def efeito_da_inscricao(inscricao):
    """O efeito da decisão sobre o CPF nesta inscrição, como a própria pessoa o lê, ou `None`."""
    return efeitos_para_identidade(
        inscricoes=[inscricao], identity_subject=inscricao.identity_subject
    ).get(inscricao.pk)


def efeitos_para_identidade(*, inscricoes, identity_subject):
    """Efeito próprio, sem revelar dados de outra identidade (FR-8461).

    Sem prazo nem canal de revisão desde a `193` (FR-9551): não há prazo, e o atendimento é o que
    o Edital informa.

    **A decisão de um caso dissolvido não vale mais** (190, FR-9226), aqui como em `aferir`: a outra
    identidade cancelou a inscrição, esta voltou a ser efetiva, e dizer "sem efeito" esconderia de
    quem a tem o recurso que o comando aceita.
    """
    ids = {item.pk for item in inscricoes if item.identity_subject == identity_subject}
    efeitos = (
        EfeitoDaInscricao.objects.filter(
            inscricao_id__in=ids,
            decisao__sucessora__isnull=True,
            decisao__caso__edital_id__in={item.edital_id for item in inscricoes},
        )
        .select_related("decisao__caso")
        .order_by("-decisao__decidida_em")
    )
    resultado = {}
    dissolvidos = {}
    for efeito in efeitos:
        caso = efeito.decisao.caso
        if caso.pk not in dissolvidos:
            dissolvidos[caso.pk] = caso_dissolvido(
                Inscricao.objects.filter(
                    edital_id=caso.edital_id,
                    status=Inscricao.Status.SUBMETIDA,
                    cpf_normalizado=caso.cpf_normalizado,
                ).only("identity_subject")
            )
        if dissolvidos[caso.pk]:
            continue
        resultado.setdefault(
            efeito.inscricao_id,
            {
                "efeito": efeito.efeito,
                "sem_efeito": efeito.efeito != EfeitoDaInscricao.Efeito.EFETIVA,
                "rotulo": {
                    EfeitoDaInscricao.Efeito.EFETIVA: "Esta inscrição permanece efetiva",
                    EfeitoDaInscricao.Efeito.SUBSTITUIDA_POR_ENVIO_POSTERIOR: (
                        "Esta inscrição foi substituída por um envio posterior"
                    ),
                    EfeitoDaInscricao.Efeito.SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL: (
                        "Esta inscrição está sem efeito por incompatibilidade de identificação"
                    ),
                }[efeito.efeito],
                # A razão do próprio efeito é o fundamento individual que pode ser exposto. A
                # fundamentação integral da decisão pode mencionar documentos ou outras pessoas.
                "fundamento": efeito.get_razao_display(),
                "decidida_em": efeito.decisao.decidida_em,
            },
        )
    return resultado
