"""Leituras escopadas da fila e do dossiê de CPF coincidente (182)."""

from dataclasses import dataclass

from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef, Prefetch, Q
from django.utils import timezone

from processo_seletivo.coincidencias.application.evidencias import (
    conteudo_vigente_do_edital,
    periodo_do_envio,
    prazo_do_envio,
)
from processo_seletivo.coincidencias.domain.autorizacao import pode_analisar
from processo_seletivo.coincidencias.domain.estados import (
    ENCERRADOS,
    EstadoDoCaso,
    SinaisDoCaso,
    derivar_estado,
)
from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente, DecisaoDeCpfCoincidente
from processo_seletivo.comissoes.domain.autorizacao import perfis_da_conferencia
from processo_seletivo.inscricoes.domain.periodo import (
    NAO_DESIGNADO,
    Periodo,
    periodo_de_inscricoes,
)
from processo_seletivo.inscricoes.domain.pessoais import mascarar_cpf
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.domain.elevacao import elevar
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
    #: O caso é da pessoa pela alocação à conferência de todos os Perfis (196, FR-9823).
    por_conferencia: bool = False


def _not_found():
    return DomainError("not_found", "Recurso não encontrado.", 404)


def inscricoes_do_caso(caso):
    return Inscricao.objects.filter(
        edital=caso.edital,
        cpf_normalizado=caso.cpf_normalizado,
        status=Inscricao.Status.SUBMETIDA,
    )


def periodo_do_caso(caso, agora=None):
    """O período de inscrições do Edital do caso: é ele o prazo do envio (193, FR-9520).

    `_carregar` o lê uma vez por Edital e o pendura no caso; sem isso, a fila leria a versão
    vigente uma vez por linha.
    """
    periodo = getattr(caso, "periodo_do_envio", None)
    return periodo if periodo is not None else periodo_do_envio(caso.edital_id, agora)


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
    from processo_seletivo.coincidencias.application.participacao import (
        _regra_que_afeta_efeitos,
        limite_do_pedido_de_revisao,
        pedido_reabre,
    )

    # Sem prazo de revisão (193, FR-9531): o pedido registrado depois da decisão reabre o caso,
    # qualquer que seja a data — salvo a decisão sob a regra da `182`, que guarda o prazo
    # publicado. É a mesma pergunta de `participacao.revisao_pendente`.
    limite = limite_do_pedido_de_revisao(decisao) if decisao is not None else None
    revisao_pendente = decisao is not None and any(
        item.natureza == "REVISAO" and pedido_reabre(item.recebida_em, decisao, limite)
        for item in caso.manifestacoes.all()
    )
    assinatura = getattr(caso, "assinatura_atual", "")
    # **A mesma conferência da porta** (`_decisao_vigente_e_completa`; revisão do #625): o
    # universo e o teto da norma. A Retificação que muda o teto deixa a decisão obsoleta para a
    # porta, e a fila precisa dizê-lo — senão o caso aparecia "Decidido", fora de "Minhas
    # atividades", com o Edital recusando por ele.
    norma_vigente = getattr(caso, "norma_vigente", None)
    cobre = decisao is None or (
        decisao.assinatura_do_universo == assinatura
        and (
            norma_vigente is None
            or _regra_que_afeta_efeitos(elevar(decisao.versao_consolidada.content)) == norma_vigente
        )
    )
    return derivar_estado(
        SinaisDoCaso(
            tem_solicitacao=bool(solicitacoes),
            janela_de_evidencia_aberta=bool(solicitacoes) and periodo_do_caso(caso, agora).aberto,
            identidades_sem_evidencia=bool(identidades - identidades_com_evidencia),
            aguarda_manifestacao=False,
            tem_decisao_vigente=decisao is not None,
            decisao_cobre_universo=cobre,
            tem_revisao_pendente=revisao_pendente,
            dissolvido=len(identidades) < 2,
        )
    )


def prazo_do_caso(caso, *, estado=None):
    """O prazo que ainda corre: o do envio do documento, e só durante a instrução (193).

    Decidido, em revisão ou dissolvido, nada espera prazo: não há prazo de revisão desde a `193`
    (FR-9530), e o dissolvido não espera nada de ninguém (190).
    """
    estado = estado or estado_do_caso(caso)
    if estado in {EstadoDoCaso.DISSOLVIDO, EstadoDoCaso.DECIDIDO, EstadoDoCaso.EM_REVISAO}:
        return None
    if not list(caso.solicitacoes.all()):
        return None
    return prazo_do_envio(periodo_do_caso(caso))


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
    from processo_seletivo.coincidencias.application.participacao import _regra_que_afeta_efeitos

    # **Uma leitura do conteúdo vigente por Edital** dá o período do envio e o teto que a decisão
    # precisa manter (revisão do #625): o custo é o mesmo de quando só o período era lido.
    agora = timezone.now()
    por_edital = {}
    for caso in casos:
        if caso.edital_id not in por_edital:
            conteudo = conteudo_vigente_do_edital(caso.edital_id, agora)
            por_edital[caso.edital_id] = (
                (Periodo(NAO_DESIGNADO), None)
                if conteudo is None
                # Sem a suspensão, como `evidencias.periodo_do_envio` (`QE-6` da 194, provisória).
                else (
                    periodo_de_inscricoes(conteudo, agora, suspensao=None),
                    _regra_que_afeta_efeitos(conteudo),
                )
            )
        caso.periodo_do_envio, caso.norma_vigente = por_edital[caso.edital_id]
        caso.inscricoes_do_universo = [
            item
            for item in universo
            if (item.edital_id, item.cpf_normalizado) == (caso.edital_id, caso.cpf_normalizado)
        ]
        from processo_seletivo.coincidencias.application.participacao import assinatura_do_universo

        caso.assinatura_atual = assinatura_do_universo(caso.inscricoes_do_universo)
    return casos


def resumos_para_atividades(*, ator, editais_presididos, agora=None, editais_da_conferencia=()):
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
    # **E quem confere** (196, FR-9823): a lista pessoal não o cobrava. `editais_da_conferencia` é
    # `{edital_id: perfis}` (`None` é todos), e o caso entra só se a alocação cobre os Perfis dele,
    # logo abaixo — **e não pela porta da gestão**: ao Gestor alocado a um Perfil, `pode_analisar`
    # aceitaria o Edital inteiro, e ele receberia os casos da presidência (code review de 18/12).
    conferidos = {
        edital_id: perfis
        for edital_id, perfis in dict(editais_da_conferencia).items()
        if edital_id not in presididos
    }
    consulta = Q(edital_id__in=presididos) | Q(edital_id__in=conferidos)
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
        # O Gestor responde pelo Edital sem presidência (o fallback); onde há presidência, o que
        # vale para ele é só a alocação, como para qualquer conferente.
        pela_gestao = gestor and not getattr(caso, "_tem_presidente", True)
        if caso.edital_id in conferidos and not pela_gestao:
            alocados = conferidos[caso.edital_id]
            necessarios = {str(perfil) for perfil in perfis}
            if alocados is not None and not (necessarios and necessarios <= alocados):
                continue
            via = "conferencia"
        elif pode_analisar(ator, caso.edital, perfis) is None:
            continue
        else:
            via = "presidencia" if caso.edital_id in presididos else "gestao"
        prazo = prazo_do_caso(caso, estado=estado)
        # Sem "Em espera" desde a `193` (FR-9533): o decidido é encerrado, e o pedido de revisão
        # registrado o devolve a "Para fazer agora" como EM_REVISAO.
        item = abertos.setdefault(
            caso.edital_id,
            {"edital": caso.edital, "quantidade": 0, "prazos": [], "via": via},
        )
        item["quantidade"] += 1
        if prazo is not None:
            item["prazos"].append(prazo)
    return [
        ResumoDeAtividade(
            edital=item["edital"],
            quantidade=item["quantidade"],
            prazo=min(item["prazos"], default=None),
            por_gestao=item["via"] == "gestao",
            por_conferencia=item["via"] == "conferencia",
        )
        for item in abertos.values()
    ]


def quantidade_aberta(*, ator, edital, agora=None):
    """Quantidade visível no caminho normal do Edital, sem revelar o caso a quem não o alcança."""
    return casos_na_fila(ator=ator, edital=edital, agora=agora)[0]


def casos_na_fila(*, ator, edital, agora=None):
    """`(em aberto, todos)` que o ator alcança, para o caminho do Edital até a fila.

    Os dois números, e não só o primeiro: o caso decidido ou dissolvido (190) não é trabalho, mas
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
        # O filtro de um estado que não existe mais — `DEFINITIVO`, num endereço guardado de
        # antes da `193` — não esconde a fila inteira: vale como nenhum filtro.
        if estado in EstadoDoCaso.__members__ and situacao.value != estado:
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
