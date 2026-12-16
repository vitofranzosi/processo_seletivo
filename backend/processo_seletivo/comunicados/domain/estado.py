"""Em que estado do Edital e do Processo se escreve e se publica comunicado (192, T-004).

**O guardião é do comunicado, e não o geral.** Todo ato da gestão sobre o Edital passa por
`ensure_processo_accepts_changes`, que recusa o Processo encerrado (FR-035 da `001`). O comunicado
não passa por ele: a exceção da G-1 mora aqui, num lugar só, e nenhum outro ato a herda — a
Retificação, a prorrogação e o aviso continuam recusados com o Processo encerrado, e um teste prova
isso.

| Edital | Processo | Resposta |
|---|---|---|
| `PUBLICADO` ou `ENCERRADO` | `ATIVO` | aceita (FR-9431) |
| `ENCERRADO` | `ENCERRADO` | aceita, com `processo_encerrado` (G-1, FR-9432) |
| `CANCELADO`, ou Processo `CANCELADO` | — | recusa `comunicado_em_edital_cancelado` (FR-9433) |
| ainda não publicado | — | recusa `comunicado_indisponivel` (FR-9433) |
"""

from dataclasses import dataclass

from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.shared.api.problems import DomainError

EDITAL_QUE_ACEITA = frozenset({Edital.Status.PUBLICADO, Edital.Status.ENCERRADO})

FRASES = {
    nomes.EM_EDITAL_CANCELADO: (
        "Este Edital foi cancelado: não recebe comunicado novo. Os já publicados continuam na "
        "página pública."
    ),
    nomes.INDISPONIVEL: "O comunicado só existe para Edital publicado.",
}


@dataclass(frozen=True)
class Admissao:
    """O estado admite o comunicado; `processo_encerrado` vai ao ato e à trilha (FR-9432)."""

    processo_encerrado: bool = False


def recusa(processo, edital):
    """O código da recusa, ou `None` quando o estado admite elaborar e publicar.

    Sem levantar nada: as telas perguntam aqui o que desenhar, e o comando pergunta de novo, sob a
    trava, por `aceita_comunicado`.
    """
    if (
        edital.status == Edital.Status.CANCELADO
        or processo.status == ProcessoSeletivo.Status.CANCELADO
    ):
        return nomes.EM_EDITAL_CANCELADO
    if edital.status not in EDITAL_QUE_ACEITA:
        return nomes.INDISPONIVEL
    if processo.status == ProcessoSeletivo.Status.ATIVO:
        return None
    # **A exceção da G-1** (aprovada pelo usuário em 16/12/2026, FR-9432): com o Processo encerrado
    # regularmente, o comunicado continua aceito, e só ele. O encerramento do Processo exige todos
    # os Editais em estado final, e o cancelado já recusou acima: resta o Edital encerrado. A
    # alternativa — recusar — obrigaria a manter o Processo ativo para informar o início das aulas,
    # o que deixaria abertos os atos que o encerramento existe para fechar.
    if (
        processo.status == ProcessoSeletivo.Status.ENCERRADO
        and edital.status == Edital.Status.ENCERRADO
    ):
        return None
    return nomes.INDISPONIVEL


def aceita_comunicado(processo, edital):
    """A admissão, ou a recusa com o código estável (409). O comando a chama sob a trava."""
    codigo = recusa(processo, edital)
    if codigo is not None:
        raise DomainError(codigo, FRASES[codigo], 409)
    return Admissao(processo_encerrado=processo.status == ProcessoSeletivo.Status.ENCERRADO)


def so_descarte(processo, edital):
    """Se o rascunho deste Edital só pode ser descartado (FR-9457): Edital ou Processo cancelado.

    O descarte é a única escrita que a recusa de estado não alcança: o rascunho de um Edital
    cancelado continua visível, e sair dele não pode depender de o Edital voltar.
    """
    return recusa(processo, edital) == nomes.EM_EDITAL_CANCELADO
