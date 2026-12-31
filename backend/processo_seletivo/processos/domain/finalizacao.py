"""Política de desfecho: Encerrado é conclusão regular, Cancelado é interrupção administrativa.

FR-005, FR-006, FR-034 e FR-035. Os dois estados são finais e nunca sinônimos: nenhum deles
retorna a estado anterior e ambos preservam Publicações, Retificações e histórico.
"""

from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.shared.api.problems import DomainError

PROCESSO_FINAL = frozenset({ProcessoSeletivo.Status.ENCERRADO, ProcessoSeletivo.Status.CANCELADO})
EDITAL_FINAL = frozenset({Edital.Status.ENCERRADO, Edital.Status.CANCELADO})

# Encerrar é a conclusão regular do fluxo ordinário; cancelar interrompe antes dela.
PROCESSO_ENCERRAVEL = frozenset({ProcessoSeletivo.Status.ATIVO})
PROCESSO_CANCELAVEL = frozenset(
    {ProcessoSeletivo.Status.EM_ELABORACAO, ProcessoSeletivo.Status.ATIVO}
)
EDITAL_ENCERRAVEL = frozenset({Edital.Status.PUBLICADO})
EDITAL_CANCELAVEL = frozenset(
    {
        Edital.Status.EM_ELABORACAO,
        Edital.Status.EM_REVISAO,
        Edital.Status.HOMOLOGADO,
        Edital.Status.PUBLICADO,
    }
)


def _reject(detail):
    return DomainError("invalid_state", detail, 409)


def ensure_processo_can_be_closed(processo, pendentes=(), impedimentos=()):
    """O encerramento exige os Editais em estado final, como o cancelamento (RC-118).

    **Decidido pelo usuário em 28/09** (`doc/registro-pre-piloto-2026-09-28.md`, *O que foi
    decidido*). Até então só o cancelamento exigia (`FR-034`), e o encerramento passava com Edital
    publicado: a regra do recebimento lê o Edital e o período, e não o Processo, de modo que o
    Edital de um Processo encerrado continuava recebendo inscrição. A `047` dizia o encerramento
    como fato e deixou a pergunta pendente (`D-003`). A saída escolhida é a do cancelamento, e não
    fazer o recebimento ler o Processo: o desfecho de cada Edital continua sendo ato próprio.

    **E o que os Editais encerrados devem a quem recorreu precisa estar cumprido** (256, FR-16000):
    depois do fim do Processo, nenhum ato que cumpriria a decisão é aceito. As frases vêm prontas,
    como no encerramento do Edital.
    """
    if processo.status in PROCESSO_FINAL:
        raise _reject("Processo em estado final não admite nova transição.")
    if processo.status not in PROCESSO_ENCERRAVEL:
        raise _reject("Somente Processo ativo pode ser encerrado.")
    if pendentes:
        raise DomainError(
            "editais_pendentes",
            "Encerre ou cancele cada Edital antes de encerrar o Processo, porque encerrar o "
            "Processo não encerra os Editais dele, e um Edital publicado continuaria recebendo "
            "inscrição. Faltam: " + _numeros(pendentes),
            409,
        )
    _recusar_por_impedimentos(impedimentos)


def _recusar_por_impedimentos(impedimentos):
    if impedimentos:
        raise DomainError(
            "pendencias_impeditivas",
            "Antes de encerrar, resolva: " + "; ".join(impedimentos) + ".",
            409,
        )


def _numeros(editais):
    return ", ".join(f"{edital.number}/{edital.year}" for edital in editais)


def ensure_processo_can_be_cancelled(processo, pendentes):
    """FR-034: o cancelamento é bloqueado enquanto houver Edital fora de estado final."""
    if processo.status in PROCESSO_FINAL:
        raise _reject("Processo em estado final não admite nova transição.")
    if processo.status not in PROCESSO_CANCELAVEL:
        raise _reject("Este Processo não pode ser cancelado.")
    if pendentes:
        raise DomainError(
            "editais_pendentes",
            "Cancele ou encerre cada Edital antes de cancelar o Processo: " + _numeros(pendentes),
            409,
        )


def ensure_edital_can_be_closed(edital, impedimentos=()):
    """FR-006: Encerrado representa a conclusão regular, depois da Publicação.

    **E a conclusão precisa ter acontecido** (113, FR-3528). Até a `113` só o estado era
    conferido, e o Edital se encerrava com recurso sem decisão, prazo recursal correndo ou
    Retificação homologada presa (A-11). `impedimentos` são as frases do que impede, prontas — a
    regra que as encontra é de aplicação (`pendencias_do_edital`), e o domínio só recusa. A recusa
    é a mesma forma da do Processo com Editais pendentes: conflito, com a lista no texto.
    """
    if edital.status in EDITAL_FINAL:
        raise _reject("Edital em estado final não admite nova transição.")
    if edital.status not in EDITAL_ENCERRAVEL:
        raise _reject("Somente Edital publicado pode ser encerrado.")
    _recusar_por_impedimentos(impedimentos)


def ensure_edital_can_be_cancelled(edital):
    if edital.status in EDITAL_FINAL:
        raise _reject("Edital em estado final não admite nova transição.")
    if edital.status not in EDITAL_CANCELAVEL:
        raise _reject("Este Edital não pode ser cancelado.")


def recusa_do_processo_em_estado_final():
    """A recusa que o Processo encerrado ou cancelado dá a quem tenta escrever num Edital dele.

    **Uma frase só, e não uma por app.** O Requerimento de Matrícula *na convocação* passou a
    recusar com ela em 04/11/2026 (FR-373 e FR-408 da `029`, revistas), e não pode chegar ao
    Processo pelo `ensure_processo_accepts_changes`: o estado que ele confere é o lido sob a trava
    do próprio comando, e não o de um objeto carregado antes dela.
    """
    return _reject(
        "O Processo Seletivo está em estado final e não admite alteração de seus Editais."
    )


def ensure_processo_accepts_changes(processo):
    """FR-035: Processo encerrado ou cancelado não recebe novas alterações em seus Editais."""
    if processo.status in PROCESSO_FINAL:
        raise recusa_do_processo_em_estado_final()


def ensure_edital_accepts_changes(edital):
    if edital.status in EDITAL_FINAL:
        raise _reject("Edital em estado final não admite alteração.")


def pending_editais(processo, editais=None):
    """Editais que ainda impedem o cancelamento e o encerramento do Processo, em ordem estável.

    `editais` são os do Processo já lidos por quem chama (a página do Processo, 147): a regra é esta
    mesma, sobre a lista, sem voltar ao banco — e continua sendo uma definição só de "pendente".
    """
    if editais is not None:
        return sorted(
            (edital for edital in editais if edital.status not in EDITAL_FINAL),
            key=lambda edital: (edital.year, edital.number, str(edital.id)),
        )
    return list(processo.editais.exclude(status__in=EDITAL_FINAL).order_by("year", "number", "id"))
