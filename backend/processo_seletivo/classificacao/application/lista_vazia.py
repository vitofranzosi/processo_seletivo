"""Por que a classificação de uma lista sai vazia, e quando ela ainda não pode sair (265).

A ordem vazia é ato: declara que ninguém ocupa posição ali. Vale para a lista sem inscrito e para a
lista em que todos já saíram, e as duas não dizem a mesma coisa. **Não vale enquanto alguém ainda
pode chegar a ela** (P-1 da `128`, opção b): a declaração não se desfaz, e seria falsa.

Lida pelo comando, pela conferência do gesto, pela tela da lista e pelo andamento, para que
nenhum prometa o que outro recusa.
"""

from collections import namedtuple

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.resultados.application import espera as quem_espera
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError

CODIGO = "ordering_awaiting_participants"

ESPERAM = "esperam"
SEM_INSCRITO = "sem_inscrito"
TODAS_ELIMINADAS = "todas_eliminadas"
NINGUEM_CHEGOU = "ninguem_chegou"

#: `inscritas` é a contagem da lista; `espera`, a de `resultados.application.espera`.
Vazia = namedtuple("Vazia", ("motivo", "inscritas", "espera"))


def ler(*, edital, conteudo, perfil_id, marco, lista_id):
    """O motivo da lista vazia. Só faz sentido para a lista que o cálculo devolveu sem ninguém."""
    da_lista = Inscricao.objects.filter(
        edital=edital, profile_id=perfil_id, status=Inscricao.Status.SUBMETIDA
    )
    if lista_id is not None:
        da_lista = da_lista.filter(modality_id=lista_id)
    ids = list(da_lista.values_list("id", flat=True))
    inscritas = len(ids)
    if not inscritas:
        return Vazia(SEM_INSCRITO, 0, quem_espera.NINGUEM)
    espera = quem_espera.antes_da_ordem(
        edital=edital, conteudo=conteudo, perfil_id=perfil_id, marco=marco, lista_id=lista_id
    )
    if not espera.inscricoes:
        espera = quem_espera.do_recurso(
            edital=edital,
            conteudo=conteudo,
            perfil_id=perfil_id,
            marco=marco,
            lista_id=lista_id,
            inscricoes=ids,
        )
    if espera.inscricoes:
        return Vazia(ESPERAM, inscritas, espera)
    eliminadas = (
        ResultadoEtapa.vigentes.filter(
            edital=edital,
            inscricao__in=da_lista,
            consequencia=ResultadoEtapa.Consequencia.ELIMINADA,
        )
        .values("inscricao_id")
        .distinct()
        .count()
    )
    motivo = TODAS_ELIMINADAS if eliminadas == inscritas else NINGUEM_CHEGOU
    return Vazia(motivo, inscritas, espera)


def da_proposta(proposta):
    """O motivo, para a proposta que `calcular_ordem` devolveu — ou `None` se ela tem alguém."""
    if proposta["posicoes"] or proposta["sem_posicao"]:
        return None
    return ler(
        edital=proposta["edital"],
        conteudo=proposta["versao"].content,
        perfil_id=proposta["perfil"]["id"],
        marco=proposta["marco"],
        lista_id=proposta["lista_id"],
    )


def recusar(proposta):
    """Levanta a recusa quando a lista sairia vazia com alguém ainda à espera."""
    vazia = da_proposta(proposta)
    if vazia is None or vazia.motivo != ESPERAM:
        return
    raise DomainError(CODIGO, frase_da_espera(vazia), 409, campo="marco")


def frase_da_espera(vazia):
    return (
        f"{quem_espera.por_extenso(vazia.espera)}. Classificar agora registraria que ninguém "
        "concorre por esta lista, e esse registro não se desfaz. "
        f"{quem_espera.o_que_fazer(vazia.espera)}"
    )


def por_extenso(vazia):
    """O que a classificação vazia declara, em uma frase sem ponto final."""
    if vazia.motivo == SEM_INSCRITO:
        return "ninguém se inscreveu nesta lista"
    if vazia.motivo == TODAS_ELIMINADAS:
        return (
            "a única pessoa inscrita nesta lista foi eliminada antes desta classificação"
            if vazia.inscritas == 1
            else f"as {vazia.inscritas} pessoas inscritas nesta lista foram eliminadas antes desta "
            "classificação"
        )
    return (
        "a única pessoa inscrita nesta lista não chegou a esta classificação"
        if vazia.inscritas == 1
        else f"nenhuma das {vazia.inscritas} pessoas inscritas nesta lista chegou a esta "
        "classificação"
    )


__all__ = [
    "CODIGO",
    "ESPERAM",
    "NINGUEM_CHEGOU",
    "SEM_INSCRITO",
    "TODAS_ELIMINADAS",
    "Vazia",
    "da_proposta",
    "frase_da_espera",
    "ler",
    "por_extenso",
    "recusar",
]
