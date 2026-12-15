"""Leituras escopadas da fila e do dossiê de CPF coincidente (182)."""

from dataclasses import dataclass

from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef, Prefetch, Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from processo_seletivo.coincidencias.application.evidencias import prazo_da_solicitacao
from processo_seletivo.coincidencias.domain.autorizacao import pode_analisar
from processo_seletivo.coincidencias.domain.estados import (
    ENCERRADOS,
    EstadoDoCaso,
    SinaisDoCaso,
    derivar_estado,
)
from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente, DecisaoDeCpfCoincidente
from processo_seletivo.comissoes.domain.autorizacao import perfis_da_conferencia
from processo_seletivo.inscricoes.domain.pessoais import mascarar_cpf
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError

POR_PAGINA = 50


@dataclass(frozen=True)
class LinhaDaFila:
    caso: CasoDeCpfCoincidente
    estado: EstadoDoCaso
    cpf_mascarado: str
    identidades: int
    inscricoes: int
    perfis: tuple
    prazo: object | None


@dataclass(frozen=True)
class ResumoDeAtividade:
    """Uma fila aberta atribuída à presidência ou, na falta dela, à gestão."""

    edital: Edital
    quantidade: int
    prazo: object | None
    por_gestao: bool
    em_espera: bool


def _not_found():
    return DomainError("not_found", "Recurso não encontrado.", 404)


def inscricoes_do_caso(caso):
    return Inscricao.objects.filter(
        edital=caso.edital,
        cpf_normalizado=caso.cpf_normalizado,
        status=Inscricao.Status.SUBMETIDA,
    )


def _fim_da_revisao(caso, decisao=None):
    solicitacao = next(iter(caso.solicitacoes.all()), None)
    versao = (
        solicitacao.versao_consolidada
        if solicitacao is not None
        else decisao.versao_consolidada
        if decisao is not None
        else None
    )
    if versao is None:
        return None
    regra = versao.content.get("coincidentCpfRule") or {}
    evento_id = regra.get("reviewEventId")
    evento = next(
        (
            item
            for item in versao.content.get("schedule") or []
            if str(item.get("id")) == str(evento_id)
        ),
        None,
    )
    return parse_datetime(evento.get("endAt")) if evento and evento.get("endAt") else None


def _decisao_vigente(caso):
    return next(
        (item for item in caso.decisoes.all() if not hasattr(item, "sucessora")),
        None,
    )


def estado_do_caso(caso, *, agora=None):
    agora = agora or timezone.now()
    solicitacoes = list(caso.solicitacoes.all())
    identidades_com_evidencia = {
        solicitacao.identity_subject
        for solicitacao in solicitacoes
        if list(solicitacao.evidencias.all())
    }
    identidades = {item.identity_subject for item in caso.inscricoes_do_universo}
    decisao = _decisao_vigente(caso)
    fim = _fim_da_revisao(caso, decisao)
    revisao_pendente = any(
        item.natureza == "REVISAO"
        and decisao is not None
        and item.recebida_em > decisao.decidida_em
        and (fim is None or item.recebida_em <= fim)
        for item in caso.manifestacoes.all()
    )
    assinatura = getattr(caso, "assinatura_atual", "")
    cobre = decisao is None or decisao.assinatura_do_universo == assinatura
    prazos = [prazo_da_solicitacao(item) for item in solicitacoes]
    evidencia_aberta = any(prazo is None or agora <= prazo for prazo in prazos)
    return derivar_estado(
        SinaisDoCaso(
            tem_solicitacao=bool(solicitacoes),
            janela_de_evidencia_aberta=evidencia_aberta,
            identidades_sem_evidencia=bool(identidades - identidades_com_evidencia),
            aguarda_manifestacao=False,
            tem_decisao_vigente=decisao is not None,
            decisao_cobre_universo=cobre,
            tem_revisao_pendente=revisao_pendente,
            revisao_encerrada=bool(fim and agora > fim),
            dissolvido=len(identidades) < 2,
        )
    )


def prazo_do_caso(caso, *, estado=None):
    """Próximo prazo operacional: evidência durante a instrução, revisão depois da decisão."""
    estado = estado or estado_do_caso(caso)
    if estado == EstadoDoCaso.DISSOLVIDO:
        # O dissolvido não espera nada de ninguém (187): o prazo da solicitação já não cobra.
        return None
    if estado in {EstadoDoCaso.DECIDIDO, EstadoDoCaso.EM_REVISAO}:
        return _fim_da_revisao(caso, _decisao_vigente(caso))
    prazos = [prazo_da_solicitacao(item) for item in caso.solicitacoes.all()]
    return min((item for item in prazos if item is not None), default=None)


def _carregar(casos, *, com_documentos=False):
    casos = list(
        casos.select_related("edital__processo").prefetch_related(
            "solicitacoes__versao_consolidada",
            "solicitacoes__evidencias",
            "consultas",
            "manifestacoes",
            Prefetch(
                "decisoes",
                queryset=DecisaoDeCpfCoincidente.objects.select_related("versao_consolidada"),
            ),
        )
    )
    if not casos:
        return casos
    consulta_do_universo = Inscricao.objects.filter(
        edital_id__in={caso.edital_id for caso in casos},
        cpf_normalizado__in={caso.cpf_normalizado for caso in casos},
        status=Inscricao.Status.SUBMETIDA,
    ).select_related("versao_aceita")
    if com_documentos:
        consulta_do_universo = consulta_do_universo.prefetch_related("documentos")
    universo = list(consulta_do_universo)
    for caso in casos:
        caso.inscricoes_do_universo = [
            item
            for item in universo
            if (item.edital_id, item.cpf_normalizado) == (caso.edital_id, caso.cpf_normalizado)
        ]
        from processo_seletivo.coincidencias.application.participacao import assinatura_do_universo

        caso.assinatura_atual = assinatura_do_universo(caso.inscricoes_do_universo)
    return casos


def resumos_para_atividades(*, ator, editais_presididos, agora=None):
    """Casos não definitivos que são trabalho do ator, sem transformar ausência de comissão em gate.

    A presidência recebe os casos dos Processos que preside. O Gestor recebe somente o fallback dos
    Processos que ainda não têm presidente ativo; ele continua podendo abrir qualquer fila do seu
    escopo pelo Centro do Edital, mas a lista pessoal não duplica o trabalho já atribuído.
    """
    from processo_seletivo.comissoes.domain.autorizacao import PERMISSAO_SISTEMICA
    from processo_seletivo.comissoes.models import Funcao, MembroComissao
    from processo_seletivo.interface.andamento import ESTADOS_COM_ANDAMENTO
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL

    if ator is None:
        return []
    presididos = {edital.id: edital for edital in editais_presididos}
    consulta = Q(edital_id__in=presididos)
    gestor = ator.can(PERMISSAO_SISTEMICA)
    if gestor:
        presidente = MembroComissao.objects.filter(
            processo_id=OuterRef("edital__processo_id"),
            ativo=True,
            funcao=Funcao.PRESIDENTE,
        )
        consulta |= Q(
            edital__processo__institution_scope=ator.institution_scope,
            _tem_presidente=False,
        )
    casos = CasoDeCpfCoincidente.objects.all()
    if gestor:
        casos = casos.annotate(_tem_presidente=Exists(presidente))
    casos = casos.filter(consulta)
    casos = casos.filter(edital__status__in=ESTADOS_COM_ANDAMENTO).exclude(
        edital__processo__status__in=PROCESSO_FINAL
    )
    abertos = {}
    for caso in _carregar(casos.order_by("edital__year", "edital__number", "edital_id", "id")):
        estado = estado_do_caso(caso, agora=agora)
        if estado in ENCERRADOS:
            continue
        perfis = {item.profile_id for item in caso.inscricoes_do_universo}
        if pode_analisar(ator, caso.edital, perfis) is None:
            continue
        prazo = prazo_do_caso(caso, estado=estado)
        # A decisão já praticada não é trabalho pendente enquanto só corre o prazo de revisão.
        # Uma manifestação posterior deriva EM_REVISAO e devolve o caso a "Para fazer agora".
        em_espera = estado == EstadoDoCaso.DECIDIDO
        item = abertos.setdefault(
            (caso.edital_id, em_espera),
            {
                "edital": caso.edital,
                "quantidade": 0,
                "prazos": [],
                "em_espera": em_espera,
            },
        )
        item["quantidade"] += 1
        if prazo is not None:
            item["prazos"].append(prazo)
    return [
        ResumoDeAtividade(
            edital=item["edital"],
            quantidade=item["quantidade"],
            prazo=min(item["prazos"], default=None),
            por_gestao=item["edital"].id not in presididos,
            em_espera=item["em_espera"],
        )
        for item in abertos.values()
    ]


def quantidade_aberta(*, ator, edital, agora=None):
    """Quantidade visível no caminho normal do Edital, sem revelar o caso a quem não o alcança."""
    return casos_na_fila(ator=ator, edital=edital, agora=agora)[0]


def casos_na_fila(*, ator, edital, agora=None):
    """`(em aberto, todos)` que o ator alcança, para o caminho do Edital até a fila.

    Os dois números, e não só o primeiro: o caso definitivo ou dissolvido (187) não é trabalho, mas
    continua sendo consulta, e sem o total o caminho até ele sumia junto com a pendência.
    """
    casos = _carregar(CasoDeCpfCoincidente.objects.filter(edital=edital).order_by("id"))
    abertos = todos = 0
    for caso in casos:
        perfis = {item.profile_id for item in caso.inscricoes_do_universo}
        if pode_analisar(ator, edital, perfis) is None:
            continue
        todos += 1
        if estado_do_caso(caso, agora=agora) not in ENCERRADOS:
            abertos += 1
    return abertos, todos


def fila(*, ator, processo_id, edital_id, pagina=1, busca="", estado=""):
    edital = (
        Edital.objects.select_related("processo")
        .filter(pk=edital_id, processo_id=processo_id)
        .first()
    )
    if edital is None:
        raise _not_found()
    alcance = perfis_da_conferencia(ator, edital)
    if alcance == set():
        raise _not_found()
    consulta = CasoDeCpfCoincidente.objects.filter(
        edital_id=edital_id, edital__processo_id=processo_id
    )
    if alcance is not None:
        inscricao_fora_do_escopo = Inscricao.objects.filter(
            edital_id=edital_id,
            cpf_normalizado=OuterRef("cpf_normalizado"),
            status=Inscricao.Status.SUBMETIDA,
        ).exclude(profile_id__in=alcance)
        consulta = consulta.annotate(
            _tem_perfil_fora_do_escopo=Exists(inscricao_fora_do_escopo)
        ).filter(_tem_perfil_fora_do_escopo=False)
    busca = (busca or "").strip()
    if busca:
        consulta = consulta.filter(edital__inscricoes__protocolo__icontains=busca).distinct()
    consulta = consulta.order_by("alterado_em", "detectado_em", "id")
    pagina_atual = Paginator(consulta, POR_PAGINA).get_page(pagina)
    casos = _carregar(pagina_atual.object_list)
    linhas = []
    for caso in casos:
        perfis = tuple(sorted({item.profile_id for item in caso.inscricoes_do_universo}, key=str))
        if pode_analisar(ator, caso.edital, set(perfis)) is None:
            continue
        situacao = estado_do_caso(caso)
        if estado and situacao.value != estado:
            continue
        linhas.append(
            LinhaDaFila(
                caso=caso,
                estado=situacao,
                cpf_mascarado=mascarar_cpf(caso.cpf_normalizado),
                identidades=len({item.identity_subject for item in caso.inscricoes_do_universo}),
                inscricoes=len(caso.inscricoes_do_universo),
                perfis=perfis,
                prazo=prazo_do_caso(caso, estado=situacao),
            )
        )
    pagina_atual.object_list = linhas
    return pagina_atual


def caso_para_ator(*, ator, processo_id, edital_id, caso_id):
    casos = _carregar(
        CasoDeCpfCoincidente.objects.filter(
            pk=caso_id, edital_id=edital_id, edital__processo_id=processo_id
        ),
        com_documentos=True,
    )
    if not casos:
        raise _not_found()
    caso = casos[0]
    perfis = {item.profile_id for item in caso.inscricoes_do_universo}
    if pode_analisar(ator, caso.edital, perfis) is None:
        raise _not_found()
    return caso
