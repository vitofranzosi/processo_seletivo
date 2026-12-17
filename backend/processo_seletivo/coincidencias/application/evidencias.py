"""Localiza e recebe prova privada sem copiar bytes da inscrição (182, FR-8421)."""

import hashlib
from dataclasses import dataclass

from django.conf import settings
from django.db import connection
from django.db.models import F
from django.utils import timezone

from processo_seletivo.coincidencias.application.participacao import caso_dissolvido
from processo_seletivo.coincidencias.models import (
    CasoDeCpfCoincidente,
    EvidenciaDeIdentificacao,
    SolicitacaoDeEvidencia,
)
from processo_seletivo.editais.domain.documentos import (
    COMPROVANTE_DE_CPF,
    DOCUMENTO_COM_FOTO,
    DOCUMENTO_COM_FOTO_E_CPF,
)
from processo_seletivo.inscricoes.domain.periodo import (
    NAO_DESIGNADO,
    Periodo,
    periodo_de_inscricoes,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.arquivos import aceitar, resumo


@dataclass(frozen=True)
class ContextoDaIdentificacao:
    inscricao: Inscricao
    caso: CasoDeCpfCoincidente
    solicitacao: SolicitacaoDeEvidencia | None
    evidencias: tuple[EvidenciaDeIdentificacao, ...]
    documentos_reaproveitados: tuple
    prazo: object | None
    instrucoes: str
    #: O caso ficou com uma só identidade (190, FR-9226): não há nada a enviar.
    dissolvido: bool = False
    #: O período de inscrições está aberto, e por isso o envio também (193, FR-9520, FR-9522).
    envio_aberto: bool = False


#: A orientação ao candidato, uma só para todo Edital desde a `193` (FR-9552). Era o texto de
#: reserva da `182`, quando o Edital não escrevia as próprias orientações.
INSTRUCOES = "Envie um documento oficial de identificação com foto em PDF."


#: O que a candidata lê quando o caso dela se dissolveu. Não diz por quê: o motivo é o cancelamento
#: de **outra** identidade, e dizer isso contaria a ela que existe outra conta com o mesmo CPF.
NADA_A_ENVIAR = (
    "Esta inscrição não precisa mais de identificação. Ela continua enviada, e não é necessário "
    "enviar documento."
)


def _universo(caso):
    return Inscricao.objects.filter(
        edital_id=caso.edital_id,
        cpf_normalizado=caso.cpf_normalizado,
        status=Inscricao.Status.SUBMETIDA,
    ).only("identity_subject")


def documentos_reaproveitaveis(
    *, edital_id, cpf_normalizado, identity_subject, versoes_conhecidas=None
):
    """Devolve os registros originais suficientes; nunca cria outro arquivo."""
    inscricoes = (
        Inscricao.objects.filter(
            edital_id=edital_id,
            cpf_normalizado=cpf_normalizado,
            identity_subject=identity_subject,
            status=Inscricao.Status.SUBMETIDA,
        )
        .select_related("versao_aceita")
        .prefetch_related("documentos")
        .order_by("-submitted_at", "-protocolo")
    )
    return documentos_reaproveitaveis_do_universo(
        inscricoes=inscricoes,
        identity_subject=identity_subject,
        versoes_conhecidas=versoes_conhecidas,
    )


def documentos_reaproveitaveis_do_universo(
    *, inscricoes, identity_subject, versoes_conhecidas=None
):
    """Aplica a mesma seleção sobre um universo já autorizado e carregado pela ficha."""
    conhecidas = versoes_conhecidas or {}
    documentos_por_tipo = {}
    proprias = sorted(
        (
            item
            for item in inscricoes
            if item.identity_subject == identity_subject
            and item.status == Inscricao.Status.SUBMETIDA
        ),
        key=lambda item: (item.submitted_at, item.protocolo, str(item.id)),
        reverse=True,
    )
    for inscricao in proprias:
        versao = conhecidas.get(inscricao.versao_aceita_id) or inscricao.versao_aceita
        por_requisito = {
            str(item.get("id")): item.get("identityEvidenceKind")
            for item in (versao.content.get("documentRequirements") or [])
            if isinstance(item, dict)
        }
        for documento in inscricao.documentos.all():
            finalidade = por_requisito.get(str(documento.requirement_id))
            if finalidade and finalidade not in documentos_por_tipo:
                documentos_por_tipo[finalidade] = documento

    combinado = documentos_por_tipo.get(DOCUMENTO_COM_FOTO_E_CPF)
    if combinado is not None:
        return (combinado,)
    foto = documentos_por_tipo.get(DOCUMENTO_COM_FOTO)
    cpf = documentos_por_tipo.get(COMPROVANTE_DE_CPF)
    if foto is not None and cpf is not None:
        return (foto, cpf)
    return ()


def periodo_do_envio(edital_id, agora=None) -> Periodo:
    """O prazo do envio é o período de inscrições da versão **vigente** (193, FR-9520, FR-9525).

    A `182` lia o Evento de evidência gravado na solicitação, na versão em que ela nasceu; a
    Retificação que prorrogasse as inscrições não movia o prazo. Lendo a vigente, a régua é a mesma
    do recebimento da inscrição (`periodo_de_inscricoes`), inclusive o período cancelado, que está
    encerrado quaisquer que sejam as datas (RC-119). O `evento_id_publicado` da solicitação deixou
    de ser lido.
    """
    agora = agora or timezone.now()
    conteudo = conteudo_vigente_do_edital(edital_id, agora)
    if conteudo is None:
        return Periodo(NAO_DESIGNADO)
    # **A suspensão das inscrições (194) não fecha esta janela** — provisoriamente, pela `QE-6` da
    # 194, pendente do usuário. A suspensão para inscrições novas; o documento é de uma inscrição já
    # enviada, como o cancelamento pela titular (`Q-SUS-6`). Lida com a suspensão, a janela fecharia
    # com as frases "o prazo terminou" e "a comissão seguirá com o que já recebeu", falsas enquanto
    # a retomada pode devolver o período.
    return periodo_de_inscricoes(conteudo, agora, suspensao=None)


def conteudo_vigente_do_edital(edital_id, agora=None):
    """O conteúdo vigente, elevado, ou `None` no Edital sem versão vigente."""
    try:
        versao = effective_version(edital_id=edital_id, at=agora or timezone.now())
    except DomainError:
        return None
    return elevar(versao.content)


def prazo_do_envio(periodo):
    """O fim do período como prazo do envio — e nenhum, no período cancelado (revisão do #625).

    O período cancelado está encerrado com o término publicado ainda no futuro (RC-119): mostrá-lo
    diria ao candidato que o prazo "terminou em" uma data que não chegou, e à fila, um prazo que não
    corre.
    """
    return None if periodo.cancelado else periodo.fim


def prazo_da_solicitacao(solicitacao, agora=None):
    """O fim do período de inscrições, ou `None` sem solicitação, sem término ou cancelado."""
    if solicitacao is None:
        return None
    return prazo_do_envio(periodo_do_envio(solicitacao.caso.edital_id, agora))


def contexto_do_titular(*, inscricao_id, identity_subject):
    inscricao = (
        Inscricao.objects.select_related("edital", "versao_aceita")
        .filter(
            pk=inscricao_id,
            identity_subject=identity_subject,
            status=Inscricao.Status.SUBMETIDA,
        )
        .first()
    )
    if inscricao is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    caso = CasoDeCpfCoincidente.objects.filter(
        edital_id=inscricao.edital_id, cpf_normalizado=inscricao.cpf_normalizado
    ).first()
    if caso is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    solicitacao = (
        SolicitacaoDeEvidencia.objects.filter(caso=caso, identity_subject=identity_subject)
        .select_related("versao_consolidada")
        .order_by("-solicitada_em", "-id")
        .first()
    )
    reaproveitados = documentos_reaproveitaveis(
        edital_id=inscricao.edital_id,
        cpf_normalizado=inscricao.cpf_normalizado,
        identity_subject=identity_subject,
    )
    if solicitacao is None and not reaproveitados:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    evidencias = tuple(solicitacao.evidencias.order_by("enviada_em", "id")) if solicitacao else ()
    periodo = periodo_do_envio(inscricao.edital_id)
    return ContextoDaIdentificacao(
        inscricao=inscricao,
        caso=caso,
        solicitacao=solicitacao,
        evidencias=evidencias,
        documentos_reaproveitados=tuple(reaproveitados),
        prazo=prazo_do_envio(periodo) if solicitacao is not None else None,
        dissolvido=caso_dissolvido(_universo(caso)),
        instrucoes=INSTRUCOES,
        envio_aberto=periodo.aberto,
    )


def _travar_envio(solicitacao, tipo):
    if connection.vendor != "postgresql":
        return
    material = f"evidencia:{solicitacao.pk}:{tipo}".encode()
    chave = int.from_bytes(hashlib.sha256(material).digest()[:8], "big", signed=True)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [chave])


def enviar(*, solicitacao, identity_subject, tipo, arquivo):
    """Acrescenta uma folha à cadeia; reenvio idêntico devolve a folha vigente."""
    if solicitacao is None or solicitacao.identity_subject != identity_subject:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    if tipo not in EvidenciaDeIdentificacao.Tipo.values:
        raise DomainError("invalid_evidence_type", "Escolha o tipo do documento.", 422)
    aceitar(
        arquivo,
        nome_original=arquivo.name,
        limite_em_bytes=settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES,
    )
    conteudo_hash = resumo(arquivo)
    with command_context() as agora:
        _travar_envio(solicitacao, tipo)
        if caso_dissolvido(_universo(solicitacao.caso)):
            raise DomainError("case_dissolved", NADA_A_ENVIAR, 409)
        if not periodo_do_envio(solicitacao.caso.edital_id, agora).aberto:
            raise DomainError(
                "evidence_period_closed",
                "O prazo para enviar este documento terminou com o período de inscrições. A "
                "comissão seguirá a análise com o que já recebeu.",
                409,
            )
        vigente = (
            EvidenciaDeIdentificacao.objects.filter(
                solicitacao=solicitacao, tipo=tipo, sucessora__isnull=True
            )
            .order_by("-enviada_em", "-id")
            .first()
        )
        if vigente is not None and vigente.sha256 == conteudo_hash:
            return vigente
        evidencia = EvidenciaDeIdentificacao(
            solicitacao=solicitacao,
            tipo=tipo,
            nome_original=arquivo.name[:255],
            tamanho=arquivo.size,
            sha256=conteudo_hash,
            antecessora=vigente,
            enviada_em=agora,
        )
        evidencia.arquivo.save(arquivo.name, arquivo, save=False)
        caminho = evidencia.arquivo.name
        try:
            evidencia.save()
            CasoDeCpfCoincidente.objects.filter(pk=solicitacao.caso_id).update(
                revisao=F("revisao") + 1, alterado_em=agora
            )
        except Exception:
            ArmazenamentoPrivado().delete(caminho)
            raise
        return evidencia


def evidencia_do_titular(*, inscricao_id, evidencia_id, identity_subject):
    contexto = contexto_do_titular(inscricao_id=inscricao_id, identity_subject=identity_subject)
    evidencia = (
        EvidenciaDeIdentificacao.objects.select_related("solicitacao__caso__edital")
        .filter(
            pk=evidencia_id,
            solicitacao__caso=contexto.caso,
            solicitacao__identity_subject=identity_subject,
        )
        .first()
    )
    if evidencia is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return contexto.inscricao, evidencia


def acoes_por_inscricao(inscricoes, *, identity_subject, agora):
    """Uma ação por caso, ancorada na inscrição própria mais recente."""
    enviadas = [
        item
        for item in inscricoes
        if item.status == Inscricao.Status.SUBMETIDA and item.identity_subject == identity_subject
    ]
    if not enviadas:
        return {}
    casos = list(
        CasoDeCpfCoincidente.objects.filter(
            edital_id__in={item.edital_id for item in enviadas},
            cpf_normalizado__in={item.cpf_normalizado for item in enviadas},
        )
    )
    # Quem ainda está no universo de cada par: o caso dissolvido não pede nada a ninguém (190).
    sujeitos = {}
    for edital_id, cpf, sujeito in Inscricao.objects.filter(
        edital_id__in={caso.edital_id for caso in casos},
        cpf_normalizado__in={caso.cpf_normalizado for caso in casos},
        status=Inscricao.Status.SUBMETIDA,
    ).values_list("edital_id", "cpf_normalizado", "identity_subject"):
        sujeitos.setdefault((edital_id, cpf), set()).add(sujeito)
    solicitacoes = {
        item.caso_id: item
        for item in SolicitacaoDeEvidencia.objects.filter(
            caso_id__in=[caso.id for caso in casos], identity_subject=identity_subject
        )
        .select_related("versao_consolidada")
        .prefetch_related("evidencias")
        .order_by("solicitada_em", "id")
    }
    acoes = {}
    periodos = {}
    for caso in casos:
        proprias = [
            item
            for item in enviadas
            if (item.edital_id, item.cpf_normalizado) == (caso.edital_id, caso.cpf_normalizado)
        ]
        if not proprias or len(sujeitos.get((caso.edital_id, caso.cpf_normalizado), ())) < 2:
            continue
        ancora = max(
            proprias,
            key=lambda item: (item.submitted_at, item.protocolo, str(item.id)),
        )
        solicitacao = solicitacoes.get(caso.id)
        if caso.edital_id not in periodos:
            periodos[caso.edital_id] = periodo_do_envio(caso.edital_id, agora)
        periodo = periodos[caso.edital_id]
        prazo = prazo_do_envio(periodo) if solicitacao is not None else None
        recebeu = solicitacao is None or bool(list(solicitacao.evidencias.all()))
        # O documento já exigido pelo Edital conta como recebido (FR-8421), como na tela. A
        # consulta só corre para quem ainda não enviou nada: é o único caso em que ela decide.
        if not recebeu:
            recebeu = bool(
                documentos_reaproveitaveis(
                    edital_id=caso.edital_id,
                    cpf_normalizado=caso.cpf_normalizado,
                    identity_subject=identity_subject,
                )
            )
        pode_enviar = pede_documento(
            solicitacao=solicitacao, recebeu=recebeu, aberto=periodo.aberto
        )
        acoes[ancora.id] = {
            "prazo": prazo,
            "pode_enviar": pode_enviar,
            "recebeu": recebeu,
            "rotulo": _rotulo(recebeu=recebeu, pode_enviar=pode_enviar),
        }
    return acoes


def pede_documento(*, solicitacao, recebeu, aberto):
    """A pendência de identificação, num lugar só (191, D-001).

    A lista, o redirecionamento e a tela perguntam aqui. Antes da revisão do PR #610 a tela
    descontava o documento reaproveitado e a lista não: o redirecionamento levava a uma tela que
    dizia "Documento já recebido". `recebeu` inclui o documento reaproveitado; o caso dissolvido
    fica de fora antes de chegar aqui, porque nos dois lugares ele já não tem ação.

    `aberto` é o período de inscrições (193, FR-9522, FR-9523): encerrado, a pendência deixa de
    ser ação, e a tela diz que o prazo terminou.
    """
    return bool(solicitacao and not recebeu and aberto)


def _rotulo(*, recebeu, pode_enviar):
    """O selo diz a ação que se espera da pessoa, e não o assunto (191, FR-9304).

    "Ação de identificação" nomeava o tema e deixava a pessoa sem saber o que fazer. O prazo vencido
    sem documento tinha o mesmo rótulo da pendência, e por isso parecia que ainda dava tempo.
    """
    if recebeu:
        return "Documento recebido"
    if pode_enviar:
        return "Confirme sua identidade"
    return "Identificação: prazo encerrado"


def pendencias_de_identificacao(acoes, inscricoes):
    """As ações que ainda pedem algo, na ordem em que a pessoa deve atendê-las (191, FR-9322).

    A mesma leitura que decide o selo decide o redirecionamento (D-001): duas definições de
    "pendente" divergiriam, e a pessoa seria levada a uma tela que a lista não marca. Prazo mais
    próximo primeiro; sem prazo, depois de todas as que têm; no empate, a inscrição mais recente.
    """
    enviadas_em = {item.id: item.submitted_at for item in inscricoes}
    pendentes = [
        {"inscricao_id": inscricao_id, **acao}
        for inscricao_id, acao in acoes.items()
        if acao["pode_enviar"]
    ]
    # Duas passadas estáveis: a segunda decide, e a primeira só desempata. A âncora é sempre uma
    # inscrição enviada, e por isso tem `submitted_at`.
    pendentes.sort(key=lambda item: enviadas_em[item["inscricao_id"]], reverse=True)
    # O `0` nunca se compara com uma data: o primeiro elemento já separa quem não tem prazo.
    pendentes.sort(key=lambda item: (item["prazo"] is None, item["prazo"] or 0))
    return pendentes
