"""Consultas públicas: expõem somente atos publicados, nunca material de elaboração."""

import base64
import binascii
import contextvars
import copy
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime

from django.db.models import Min, Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from processo_seletivo.publicacoes.models import Publicacao
from processo_seletivo.publicacoes.models_retificacao import Retificacao, VersaoConsolidada
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.unidades.domain.rotulos import quem_assinou

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
PUBLICACAO = "PUBLICACAO"
RETIFICACAO = "RETIFICACAO"
VERSAO_CONSOLIDADA = "VERSAO_CONSOLIDADA"
_KIND_ORDER = {PUBLICACAO: 0, RETIFICACAO: 1, VERSAO_CONSOLIDADA: 2}


def _not_found():
    return DomainError("not_found", "Recurso não encontrado.", 404)


#: A versão vigente lida uma vez por Edital, dentro de uma requisição de leitura (160, R-009).
#: `None` fora do contexto: aí cada chamada vai ao banco, como sempre foi.
_VERSOES_DA_REQUISICAO = contextvars.ContextVar("versoes_da_requisicao", default=None)


@contextmanager
def versao_vigente_da_requisicao():
    """Memoriza `effective_version` por Edital, só enquanto dura o bloco, e só para o vigente.

    **Reler dentro da requisição não é cache** (D-009 da `160`): não há estado que sobreviva à
    resposta, e por isso nada a invalidar. As funções de outras features que a derivação do
    andamento chama releem a versão cada uma por si — cerca de 25 vezes por Edital, medidas no
    estudo —, e é isso que este contexto poupa.

    **A memória vale para todo instante entre a abertura do bloco e a próxima vigência daquele
    Edital** (revisão do #511): cada leitura continua usando o seu próprio `now()`, como antes, e
    nenhuma data é congelada; a versão guardada serve enquanto nenhuma outra começar a valer, o que
    se sabe numa consulta a mais por Edital. Uma chamada com instante anterior à abertura é a
    leitura de um ato pela norma que ele citou, e vai direto ao banco. **Só leitura**: as views de
    GET o abrem; nenhum comando o abre.

    Cada chamada recebe uma cópia do conteúdo, para que quem o altera em memória não contamine a
    seguinte. A cópia custa uma fração da consulta que poupa: 0,075 ms contra 0,85 ms num conteúdo
    de 10 KB, medidos nos cenários de treinamento em 12/11/2026.
    """
    token = _VERSOES_DA_REQUISICAO.set({"abertura": timezone.now(), "versoes": {}})
    try:
        yield
    finally:
        _VERSOES_DA_REQUISICAO.reset(token)


def _proxima_vigencia(edital_id, depois_de):
    return (
        VersaoConsolidada.objects.filter(edital_id=edital_id, valid_from__gt=depois_de)
        .order_by("valid_from")
        .values_list("valid_from", flat=True)
        .first()
    )


def aquecer_a_versao_vigente(edital_ids):
    """Põe na memória da requisição a versão vigente de vários Editais, em três consultas (247).

    Devolve o mesmo que `versoes_vigentes`. Sem isto, cada Edital pagava duas consultas na primeira
    leitura; com trinta, sessenta. Fora do contexto, é só `versoes_vigentes`.
    """
    memoria = _VERSOES_DA_REQUISICAO.get()
    if memoria is None:
        return versoes_vigentes(edital_ids=edital_ids)
    abertura, guardadas = memoria["abertura"], memoria["versoes"]
    faltam = [edital_id for edital_id in edital_ids if str(edital_id) not in guardadas]
    if faltam:
        vigentes = versoes_vigentes(edital_ids=faltam, at=abertura)
        proximas = dict(
            VersaoConsolidada.objects.filter(edital_id__in=list(vigentes), valid_from__gt=abertura)
            .order_by()
            .values_list("edital_id")
            .annotate(Min("valid_from"))
        )
        for edital_id, versao in vigentes.items():
            guardadas[str(edital_id)] = (versao, proximas.get(edital_id))
    return {
        edital_id: effective_version(edital_id=edital_id, at=abertura)
        for edital_id in edital_ids
        if str(edital_id) in guardadas and not isinstance(guardadas[str(edital_id)][0], DomainError)
    }


def effective_version(*, edital_id, at=None):
    """Versão vigente no instante informado, sem aplicar vigências ainda não iniciadas."""
    memoria = _VERSOES_DA_REQUISICAO.get()
    momento = at or timezone.now()
    if memoria is None or momento < memoria["abertura"]:
        return _versao_vigente(edital_id=edital_id, at=momento)
    chave = str(edital_id)
    if chave not in memoria["versoes"]:
        abertura = memoria["abertura"]
        try:
            lida = _versao_vigente(edital_id=edital_id, at=abertura)
        except DomainError as erro:
            # A falta de versão também se guarda: sem isto, cada leitura da derivação voltava ao
            # banco para ouvir a mesma recusa (revisão do #511).
            lida = erro
        memoria["versoes"][chave] = (lida, _proxima_vigencia(edital_id, abertura))
    lida, proxima = memoria["versoes"][chave]
    if proxima is not None and momento >= proxima:
        return _versao_vigente(edital_id=edital_id, at=momento)
    if isinstance(lida, DomainError):
        raise lida
    copia = copy.copy(lida)
    copia.content = copy.deepcopy(lida.content)
    return copia


def _versao_vigente(*, edital_id, at=None):
    moment = at or timezone.now()
    version = (
        VersaoConsolidada.objects.filter(edital_id=edital_id, valid_from__lte=moment)
        .prefetch_related("proveniencias")
        .order_by("-valid_from", "-materialized_at")
        .first()
    )
    if version is None:
        raise DomainError(
            "no_effective_version",
            "Não havia conteúdo vigente para este Edital no instante consultado.",
            404,
        )
    return version


def consolidated_version(*, versao_id):
    try:
        return VersaoConsolidada.objects.prefetch_related("proveniencias").get(pk=versao_id)
    except VersaoConsolidada.DoesNotExist as exc:
        raise _not_found() from exc


def published_publication(*, publicacao_id):
    try:
        return Publicacao.objects.select_related("documento", "retificacao").get(pk=publicacao_id)
    except Publicacao.DoesNotExist as exc:
        raise _not_found() from exc


def published_retification(*, retificacao_id):
    """Retificação ainda não publicada não existe para o público (FR-031)."""
    try:
        return (
            Retificacao.objects.select_related("publication")
            .prefetch_related("alteracoes")
            .get(pk=retificacao_id, status=Retificacao.Status.PUBLICADA)
        )
    except Retificacao.DoesNotExist as exc:
        raise _not_found() from exc


def _sort_key(entry):
    return (entry["occurredAt"], _KIND_ORDER[entry["kind"]], str(entry["item"].id))


def _encode_cursor(entry):
    occurred_at, kind_rank, identifier = _sort_key(entry)
    raw = f"{occurred_at.isoformat()}|{kind_rank}|{identifier}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def _decode_cursor(cursor):
    try:
        occurred_at, kind_rank, identifier = (
            base64.urlsafe_b64decode(cursor.encode()).decode().split("|", 2)
        )
        moment = parse_datetime(occurred_at)
        if moment is None:
            raise ValueError(occurred_at)
        return (moment, int(kind_rank), identifier)
    except (ValueError, UnicodeDecodeError, binascii.Error) as exc:
        raise DomainError("invalid_cursor", "O cursor informado é inválido.", 400) from exc


def parse_limit(value):
    if value in (None, ""):
        return DEFAULT_LIMIT
    try:
        limit = int(value)
    except (TypeError, ValueError) as exc:
        raise DomainError("invalid_limit", "O limite deve ser um inteiro.", 400) from exc
    if not 1 <= limit <= MAX_LIMIT:
        raise DomainError("invalid_limit", f"O limite deve estar entre 1 e {MAX_LIMIT}.", 400)
    return limit


def _after_cursor(campo, rank, after):
    """Filtro que reproduz, no banco, a comparação `(instante, tipo, id) > cursor`.

    Cada fonte tem um `rank` fixo, então o desempate por tipo é constante dentro dela: ou toda a
    fonte vem depois do cursor no instante empatado, ou nenhuma, ou desempata pelo identificador.
    """
    momento, rank_do_cursor, identificador = after
    depois = Q(**{f"{campo}__gt": momento})
    empate = Q(**{campo: momento})
    if rank > rank_do_cursor:
        return depois | empate
    if rank < rank_do_cursor:
        return depois
    return depois | (empate & Q(id__gt=identificador))


def _pagina_da_fonte(queryset, *, campo, kind, cursor, limit):
    """Os `limit + 1` primeiros desta fonte a partir do cursor, ordenados no banco.

    O `+1` é o que responde "há mais?" sem contar o resto. Ordenar e cortar aqui é o ponto da
    FR-024: antes, as três fontes vinham inteiras para a memória, eram concatenadas, ordenadas
    em Python e só então fatiadas — o número de consultas era constante, mas o volume lido
    crescia com todo o histórico do Edital.
    """
    if cursor:
        queryset = queryset.filter(_after_cursor(campo, _KIND_ORDER[kind], cursor))
    ordenado = queryset.order_by(campo, "id")[: limit + 1]
    return [
        {"kind": kind, "item": item, "occurredAt": _valor_do_campo(item, campo)}
        for item in ordenado
    ]


def _valor_do_campo(item, campo):
    valor = item
    for parte in campo.split("__"):
        valor = getattr(valor, parte)
    return valor


def public_history(*, edital_id, cursor=None, limit=DEFAULT_LIMIT):
    """Edital original, Retificações publicadas e versões consolidadas, em ordem cronológica.

    Cada fonte devolve no máximo `limit + 1` linhas já ordenadas pelo banco; a mescla acontece
    sobre no máximo três vezes isso. Como a página global é o menor prefixo das três, os
    `limit + 1` primeiros de cada fonte necessariamente contêm os `limit` primeiros do todo — e
    `has_more` continua exato sem precisar contar o restante.
    """
    after = _decode_cursor(cursor) if cursor else None
    entries = _pagina_da_fonte(
        Publicacao.objects.filter(edital_id=edital_id).select_related("documento"),
        campo="published_at",
        kind=PUBLICACAO,
        cursor=after,
        limit=limit,
    )
    entries += _pagina_da_fonte(
        Retificacao.objects.filter(edital_id=edital_id, status=Retificacao.Status.PUBLICADA)
        .select_related("publication")
        .prefetch_related("alteracoes"),
        campo="publication__published_at",
        kind=RETIFICACAO,
        cursor=after,
        limit=limit,
    )
    entries += _pagina_da_fonte(
        # Sem o prefetch, a proveniência de cada versão vira uma consulta própria e o
        # custo do histórico cresce com o número de Retificações.
        VersaoConsolidada.objects.filter(edital_id=edital_id).prefetch_related("proveniencias"),
        campo="valid_from",
        kind=VERSAO_CONSOLIDADA,
        cursor=after,
        limit=limit,
    )
    entries.sort(key=_sort_key)
    page = entries[:limit]
    has_more = len(entries) > limit
    return page, (_encode_cursor(page[-1]) if page and has_more else None)


def atos_publicados(*, edital_id):
    """Os atos publicados de um Edital, em ordem cronológica — a abertura e cada Retificação.

    **Por que não é o `public_history`.** Aquele serve à API pública e faz três coisas que uma
    página não quer: mescla um terceiro tipo — a Versão Consolidada —, pagina por cursor, e devolve
    `limit` linhas do conjunto **misturado**. Filtrar a versão consolidada depois de paginar
    produziria páginas curtas ou vazias por acaso: um Edital com muitas versões devolveria uma
    primeira página só de versões, e a Retificação que interessa cairia na segunda.

    E há a razão de domínio, que é a que decide: a Versão Consolidada é a máquina que produz o
    conteúdo vigente, não um ato que alguém praticou. Numa página pública ela é ruído. O que a
    pessoa precisa saber é **quem publicou o quê, e quando** (024, FR-129, D-006).

    Sem cursor de propósito: um Edital tem uma abertura e um punhado de Retificações. Paginar isso
    seria inventar um problema.

    **Só Retificação publicada entra.** Em elaboração, em revisão, homologada e cancelada não são
    atos publicados — anunciá-las diria ao público que o Edital mudou antes de ele ter mudado.
    """
    # `select_related` da base **não** é detalhe de desempenho: quem consome lê
    # `retificacao.base_snapshot.content` para dar nome às entidades alteradas, e sem isto cada
    # Retificação vira uma consulta própria trazendo o conteúdo publicado inteiro do Edital. Numa
    # página anônima, sem cache, o custo cresce com o histórico — que é o que ela veio mostrar.
    retificacoes = {
        item.publication_id: item
        for item in Retificacao.objects.filter(
            edital_id=edital_id, status=Retificacao.Status.PUBLICADA, publication__isnull=False
        )
        .select_related("base_snapshot")
        .prefetch_related("alteracoes")
    }
    atos = []
    for publicacao in Publicacao.objects.filter(edital_id=edital_id).order_by(
        "published_at", "publication_order"
    ):
        retificacao = retificacoes.get(publicacao.id)
        atos.append(
            {
                "natureza": "retificacao" if retificacao else "abertura",
                "publicado_em": publicacao.published_at,
                "vigente_desde": publicacao.effective_at,
                "documento_id": publicacao.id,
                "retificacao": retificacao,
            }
        )
    return atos


def participantes_do_edital(edital):
    """Quem elaborou, homologou e publicou — base da segregação de funções (FR-012).

    A regra é do domínio e é ele quem recusa; a tela precisa desses nomes para comunicar a
    exigência **antes** da tentativa, e não só depois da recusa.
    """
    from processo_seletivo.publicacoes.models import Homologacao, Publicacao, RevisaoEdital

    revisao = RevisaoEdital.objects.filter(edital=edital).order_by("-submitted_at").first()
    homologacao = (
        Homologacao.objects.filter(revisao=revisao, revoked_at__isnull=True)
        .order_by("-homologated_at")
        .first()
        if revisao
        else None
    )
    publicacao = (
        Publicacao.objects.filter(edital=edital, revisao__isnull=False)
        .order_by("-publication_order")
        .first()
    )
    return {
        "elaborou": revisao.prepared_by if revisao else "",
        "elaborou_em": revisao.submitted_at if revisao else None,
        "homologou": homologacao.homologated_by if homologacao else "",
        "homologou_em": homologacao.homologated_at if homologacao else None,
        "publicou": publicacao.published_by if publicacao else "",
        "publicou_em": publicacao.published_at if publicacao else None,
        "signatario": (
            quem_assinou(publicacao.signatory_name, publicacao.signatory_role) if publicacao else ""
        ),
        # A unidade congelada na Publicação, ao lado de quem respondeu pelo ato (060, FR-1131).
        "unidade": publicacao.unidade_nome if publicacao else "",
    }


def participantes_em_lote(editais):
    """`participantes_do_edital` para vários Editais, em duas consultas (104, R-004).

    Só o que a segregação e a espera precisam: quem submeteu a revisão mais recente e quando, e
    quem a homologou e quando. A Lista e a faixa de ações leem isto para a página inteira; ler por
    Edital seria o custo por linha que a 104 existe para não ter. A regra de "a revisão mais
    recente" e "a homologação não revogada dela" é a mesma de `participantes_do_edital`.
    """
    from processo_seletivo.publicacoes.models import Homologacao, RevisaoEdital

    ids = [edital.id for edital in editais]
    revisoes = {}
    for revisao in RevisaoEdital.objects.filter(edital_id__in=ids).order_by(
        "edital_id", "-submitted_at"
    ):
        revisoes.setdefault(revisao.edital_id, revisao)
    homologacoes = {}
    for homologacao in Homologacao.objects.filter(
        revisao__in=[revisao.id for revisao in revisoes.values()], revoked_at__isnull=True
    ).order_by("revisao_id", "-homologated_at"):
        homologacoes.setdefault(homologacao.revisao_id, homologacao)
    resultado = {}
    for edital_id in ids:
        revisao = revisoes.get(edital_id)
        homologacao = homologacoes.get(revisao.id) if revisao else None
        resultado[edital_id] = {
            "elaborou": revisao.prepared_by if revisao else "",
            "elaborou_em": revisao.submitted_at if revisao else None,
            "homologou": homologacao.homologated_by if homologacao else "",
            "homologou_em": homologacao.homologated_at if homologacao else None,
        }
    return resultado


def impede_por_segregacao(participantes, ator):
    """Publicar exige que outra pessoa tenha elaborado ou homologado (FR-021 da 001)."""
    return bool(
        participantes["elaborou"]
        and participantes["elaborou"] == participantes["homologou"] == ator.subject
    )


def homologar_fecharia_a_publicacao(participantes, ator):
    """Homologar o que esta pessoa mesma elaborou fecha, para ela, a porta de publicar.

    **A mesma regra, lida um ato antes.** A conferência de segregação só corria em `publicar`, e
    quem elaborava e homologava a mesma revisão descobria o impedimento na terceira tela — com o
    ato do meio já praticado e irreversível pela via comum. O fato existe antes: depois desta
    homologação, `elaborou` e `homologou` serão a mesma pessoa, que é exatamente o que
    `impede_por_segregacao` recusa.

    Não impede homologar, e não deveria: acumular os dois papéis é permitido, e em equipe de duas
    ou três pessoas é o caso comum. O que ela precisa saber é que a publicação ficará com outra
    pessoa.
    """
    return bool(participantes["elaborou"] and participantes["elaborou"] == ator.subject)


def versoes_vigentes(*, edital_ids, at=None):
    """A versão vigente de cada Edital da lista, num par de consultas (023, FR-004a).

    É a forma em lote de `effective_version`, e existe pela mesma razão que `selecoes_publicas` já
    resolvia assim para a vitrine: chamar o seletor por Edital custaria uma consulta por linha, e a
    tela que a usa é uma lista paginada.

    A regra de desempate é a mesma dele — maior `valid_from` que já começou, e entre iguais a
    materialização mais recente. **Precisa continuar sendo a mesma**: duas respostas para "qual
    versão vigora" é o defeito que este módulo existe para não ter.
    """
    moment = at or timezone.now()
    vigentes = {}
    for edital_id, versao_id in (
        VersaoConsolidada.objects.filter(edital_id__in=list(edital_ids), valid_from__lte=moment)
        .order_by("edital_id", "-valid_from", "-materialized_at")
        .values_list("edital_id", "id")
    ):
        vigentes.setdefault(edital_id, versao_id)
    return {
        versao.edital_id: versao
        for versao in VersaoConsolidada.objects.filter(id__in=list(vigentes.values()))
    }


def _campo_vigente(campo, *, edital_ids, at):
    """Um campo só do conteúdo vigente de cada Edital, numa consulta: `{edital_id: valor}`.

    A mesma regra de desempate de `versoes_vigentes`, logo acima — e por isso mora aqui, ao lado
    dela. Ler a versão inteira de cada Edital da unidade seria megabytes para uma resposta curta.
    """
    vigentes = {}
    for edital_id, valor in (
        VersaoConsolidada.objects.filter(
            edital_id__in=list(edital_ids), valid_from__lte=at or timezone.now()
        )
        .order_by("edital_id", "-valid_from", "-materialized_at")
        .values_list("edital_id", f"content__{campo}")
    ):
        vigentes.setdefault(edital_id, valor)
    return vigentes


def cronogramas_vigentes(*, edital_ids, at=None):
    """O Cronograma vigente de cada Edital: o que basta para saber o período de inscrições (232)."""
    return _campo_vigente("schedule", edital_ids=edital_ids, at=at)


def validades_vigentes(*, edital_ids, at=None):
    """A regra de validade (187) da versão vigente de cada Edital, numa consulta (T-017).

    `None` onde não há regra.
    """
    return _campo_vigente("validity", edital_ids=edital_ids, at=at)


def selecoes_publicas(*, at=None):
    """As seleções que uma pessoa de fora pode consultar, com a versão vigente de cada uma.

    "Publicamente consultável" é o que já significava na API pública: existe versão consolidada
    cuja vigência começou. Não há estado novo a inventar — a `001` já decidiu o que é público
    quando decidiu o que a consulta anônima devolve.

    **Cancelado não entra na vitrine, e continua alcançável pelo endereço.** A Publicação é
    imutável e o histórico não se apaga (princípio II), mas listar como oportunidade uma seleção
    cancelada convidaria alguém a se inscrever no que não existe mais. A distinção é entre
    *anunciar* e *preservar*.

    Duas consultas, e a primeira não carrega o conteúdo: `values_list` decide qual versão vence
    por Edital lendo só identificador e vigência, e a segunda materializa apenas as vencedoras.
    Ordenar e escolher em memória sobre o conteúdo inteiro faria a vitrine crescer com o
    histórico, não com o número de seleções.
    """
    from processo_seletivo.processos.models import Edital

    moment = at or timezone.now()
    vigentes = {}
    for edital_id, versao_id in (
        VersaoConsolidada.objects.filter(valid_from__lte=moment)
        .exclude(edital__status=Edital.Status.CANCELADO)
        .order_by("edital_id", "-valid_from", "-materialized_at")
        .values_list("edital_id", "id")
    ):
        vigentes.setdefault(edital_id, versao_id)
    return list(
        VersaoConsolidada.objects.filter(id__in=list(vigentes.values()))
        .select_related("edital", "edital__processo")
        .order_by("-valid_from", "-materialized_at")
    )


def selecao_publica(*, edital_id, at=None):
    """A versão vigente de uma seleção, para o canal público.

    Diferente de `selecoes_publicas`, **não** exclui o cancelado: a página de um Edital publicado
    continua consultável depois de encerrado (FR-017) e depois de cancelado, porque o que foi
    publicado permanece. O que muda é ser anunciado, não ser lido.
    """
    versao = effective_version(edital_id=edital_id, at=at)
    return (
        VersaoConsolidada.objects.select_related("edital", "edital__processo")
        .filter(pk=versao.pk)
        .first()
    )


# ---------------------------------------------------------------------------
# Leituras que a gestão e o kit de divulgação compartilham (111, D-002)
#
# Moravam na agenda (`101`) e no relatório do Edital (`099`), em `interface/`. Desceram para cá,
# **sem mudar o corpo**, quando a ficha de divulgação do portal passou a precisar delas: o portal
# não importa a gestão, e uma terceira cópia seria a segunda interpretação que a 111 recusa.
# ---------------------------------------------------------------------------


def retificacoes_a_vigorar(edital_ids, agora):
    """`{edital_id: vigora_em}` — a primeira versão de vigência futura de cada Edital (`101`).

    Uma consulta agregada, sem materializar conteúdo: quem anuncia a Retificação não a aplica, então
    não precisa saber o que ela muda.
    """
    if not edital_ids:
        return {}
    return {
        linha["edital_id"]: linha["vigora_em"]
        for linha in VersaoConsolidada.objects.filter(
            edital_id__in=edital_ids, valid_from__gt=agora
        )
        .values("edital_id")
        .annotate(vigora_em=Min("valid_from"))
    }


def versoes_original_e_vigente(edital, agora):
    """`(conteúdo original, conteúdo vigente)` no instante, ou `(None, None)` sem versão."""
    versoes = list(
        VersaoConsolidada.objects.filter(edital=edital, valid_from__lte=agora).order_by(
            "valid_from", "materialized_at"
        )
    )
    return (versoes[0].content, versoes[-1].content) if versoes else (None, None)


def retificacoes_publicadas(edital, agora):
    """As Retificações publicadas até `agora`, na ordem de publicação: a numeração (`099`)."""
    return list(
        Retificacao.objects.filter(
            edital=edital,
            status=Retificacao.Status.PUBLICADA,
            publication__published_at__lte=agora,
        )
        .select_related("base_snapshot", "publication")
        .prefetch_related("alteracoes")
        .order_by("publication__published_at")
    )


@dataclass(frozen=True)
class Prorrogacao:
    prorrogado: bool
    termino_original: datetime | None
    termino_vigente: datetime | None


def _evento_das_inscricoes(conteudo):
    for evento in (conteudo or {}).get("schedule") or []:
        if evento.get("isRegistrationPeriod"):
            return evento
    return None


def _quando(valor):
    if not valor:
        return None
    if isinstance(valor, datetime):
        return valor
    return datetime.fromisoformat(str(valor))


def prorrogacao(original, vigente):
    """O término das inscrições foi adiado entre o conteúdo original e o vigente?

    **Instantes, e não datas**: adiar o término no mesmo dia, mais tarde, é prorrogação. Quem diz
    a prorrogação por extenso decide se a hora precisa aparecer (111, FR-3417).
    """
    termino_original = _quando((_evento_das_inscricoes(original) or {}).get("endAt"))
    termino_vigente = _quando((_evento_das_inscricoes(vigente) or {}).get("endAt"))
    return Prorrogacao(
        prorrogado=bool(
            termino_original and termino_vigente and termino_vigente > termino_original
        ),
        termino_original=termino_original,
        termino_vigente=termino_vigente,
    )
