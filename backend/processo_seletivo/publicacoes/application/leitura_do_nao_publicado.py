"""Quem lê o que ainda não foi publicado — a regra, num lugar só (112, FR-3506).

Dois níveis, porque são duas perguntas: saber que o ato **existe** e ler o que ele **diz**. Quem
constitui a comissão precisa da primeira antes da publicação, e não precisa da segunda.

**"Publicado" é ter Publicação, e não a situação** (FR-3501): o Edital cancelado pode ter sido
publicado ou não. A Publicação é append-only, e por isso o alcance de um ato publicado não volta a
cair.

Quem tem `rascunho:ler` não paga consulta nenhuma; para os demais a pergunta entra na própria
consulta de quem lista, ou custa uma por requisição (FR-3526).

**Quem entra só pela comissão conhece só os Processos dela** (249, FR-15203), publicados ou não. Os
demais respondem como inexistentes: o que está publicado continua no portal, e a gestão mostraria
mais do que ele. O recorte mora aqui porque é daqui que a lista, a visão e a porta de toda rota com
Processo ou Edital já leem.
"""

from enum import IntEnum

from django.db.models import BooleanField, Exists, ExpressionWrapper, OuterRef, Q

from processo_seletivo.comissoes.models import MembroComissao
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.models import Publicacao
from processo_seletivo.publicacoes.models_retificacao import Retificacao

LER = "rascunho:ler"
#: A trilha mostra os atos em preparação, e quem audita precisa chegar a ela (FR-3504).
AUDITAR = "auditoria:consultar"


class Alcance(IntEnum):
    NENHUM = 0
    EXISTENCIA = 1
    CONTEUDO = 2


def le_o_conteudo(ator):
    """O conteúdo de qualquer ato não publicado do escopo, Edital ou Retificação (FR-3503)."""
    return ator is not None and ator.can(LER)


def conhece_todos(ator):
    """Quem sabe de todos os Processos da unidade, publicados ou não."""
    return ator.na_unidade(LER) or ator.na_unidade(AUDITAR)


def _da_comissao(ator, processo):
    """O vínculo vigente da pessoa com o Processo, em qualquer função (FR-3504, P-3)."""
    return Q(
        Exists(
            MembroComissao.objects.filter(
                processo=OuterRef(processo), identity_subject=ator.subject, ativo=True
            )
        )
    )


def _sabe_antes(ator, processo):
    """Quem sabe do Edital antes da publicação: a comissão, ou o papel que o lê naquele Processo.

    O papel que não lê rascunho na unidade também não o lê num Processo só (259): o Julgador sabe do
    Edital quando ele sai, como sempre.
    """
    em = ator.processos_em_que(LER)
    sabe = _da_comissao(ator, processo)
    return sabe | Q(**{f"{processo}__in": em}) if em else sabe


def _e_dela(ator, processo):
    """Os Processos de quem não tem papel na unidade: a comissão, ou um papel que vale só neles."""
    dela = _da_comissao(ator, processo)
    if not ator.nos_processos:
        return dela
    return dela | Q(**{f"{processo}__in": list(ator.nos_processos)})


def _publicado(edital="pk"):
    return Exists(Publicacao.objects.filter(edital=OuterRef(edital)))


def publicados(consulta):
    """`consulta` de Editais só com os que têm Publicação, para quem age fora da unidade."""
    return consulta.filter(_publicado())


def editais_conhecidos(ator, consulta):
    """`consulta` de Editais sem os que a pessoa não pode saber que existem (FR-3504).

    O escopo é de quem chama, como em toda consulta da gestão.
    """
    if conhece_todos(ator):
        return consulta
    if ator.so_pela_comissao:
        consulta = consulta.filter(_e_dela(ator, "processo"))
    return consulta.filter(Q(_publicado()) | _sabe_antes(ator, "processo"))


def processos_conhecidos(ator, consulta):
    """`consulta` de Processos com ao menos um Edital conhecido, ou com vínculo (FR-3513).

    O Processo sem Edital nenhum só aparece a quem tem o vínculo ou conhece todos: a existência dele
    já anuncia um Edital que ainda não há.
    """
    if conhece_todos(ator):
        return consulta
    if ator.so_pela_comissao:
        consulta = consulta.filter(_e_dela(ator, "pk"))
    com_publicacao = Exists(Publicacao.objects.filter(edital__processo=OuterRef("pk")))
    return consulta.filter(Q(com_publicacao) | _sabe_antes(ator, "pk"))


def alcance_do_edital(ator, edital_id):
    """O que a pessoa lê deste Edital. De outra unidade ou inexistente é `NENHUM`.

    **Quem lê o conteúdo recebe `CONTEUDO` sem consulta**, e a busca pelo escopo continua sendo de
    quem abre o Edital.
    """
    if ator.na_unidade(LER):
        return Alcance.CONTEUDO
    linha = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .annotate(
            tem_publicacao=_publicado(),
            sabe_antes=ExpressionWrapper(
                _sabe_antes(ator, "processo"), output_field=BooleanField()
            ),
            e_dela=ExpressionWrapper(_e_dela(ator, "processo"), output_field=BooleanField()),
        )
        .values_list("tem_publicacao", "sabe_antes", "e_dela", "processo_id")
        .first()
    )
    if linha is None:
        return Alcance.NENHUM
    tem_publicacao, sabe_antes, e_dela, processo_id = linha
    if ator.no(processo_id).can(LER):
        return Alcance.CONTEUDO
    if ator.so_pela_comissao and not e_dela:
        return Alcance.NENHUM
    if tem_publicacao:
        return Alcance.CONTEUDO
    return Alcance.EXISTENCIA if sabe_antes or ator.can(AUDITAR) else Alcance.NENHUM


def alcance_da_retificacao(ator, retificacao_id):
    """Publicada, é de todos do escopo; antes disso, só de quem lê o conteúdo (FR-3505, P-4)."""
    if ator.na_unidade(LER):
        return Alcance.CONTEUDO
    dela = ator.processos_em_que(LER)
    if dela and Retificacao.objects.filter(pk=retificacao_id, edital__processo__in=dela).exists():
        return Alcance.CONTEUDO
    consulta = Retificacao.objects.filter(
        pk=retificacao_id,
        edital__institution_scope=ator.institution_scope,
        publication__isnull=False,
    )
    if ator.so_pela_comissao:
        consulta = consulta.filter(_e_dela(ator, "edital__processo"))
    publicada = consulta.exists()
    return Alcance.CONTEUDO if publicada else Alcance.NENHUM


def conhece_o_processo(ator, processo_id):
    """Se o Processo aparece a esta pessoa (FR-3513). A quem conhece todos, sem consulta."""
    if conhece_todos(ator):
        return True
    return processos_conhecidos(
        ator,
        ProcessoSeletivo.objects.filter(pk=processo_id, institution_scope=ator.institution_scope),
    ).exists()
