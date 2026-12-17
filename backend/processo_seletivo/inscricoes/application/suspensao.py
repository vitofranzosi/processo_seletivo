"""A suspensão e a retomada das inscrições (194): as leituras, a prévia e os dois atos.

**As leituras vêm primeiro**, porque são o que todo chamador da régua do período precisa: a
régua é pura e exige a suspensão aberta como parâmetro (FR-9622, T-003), e é daqui que ela sai.
Uma consulta por Edital (`suspensao_aberta`), ou uma por lista (`suspensoes_abertas`), para que as
telas que listam Editais não paguem uma consulta por linha (T-004).
"""

from django.utils import timezone

from processo_seletivo.inscricoes.domain.suspensao import Suspensao
from processo_seletivo.inscricoes.models import SuspensaoDasInscricoes
from processo_seletivo.shared.api.problems import DomainError


def _abertas():
    return SuspensaoDasInscricoes.objects.filter(retomada__isnull=True)


def _memoria():
    """A memória da requisição de leitura, a mesma da versão vigente (160, R-009), ou `None`.

    **Reler dentro da requisição não é cache**: o bloco só existe nas views de GET, onde ato nenhum
    acontece, e nada sobrevive à resposta. A derivação do andamento e o sorteio perguntam pela
    suspensão de um Edital várias vezes numa página, e é isso que a memória poupa.
    """
    from processo_seletivo.publicacoes.application.selectors import _VERSOES_DA_REQUISICAO

    memoria = _VERSOES_DA_REQUISICAO.get()
    return None if memoria is None else memoria.setdefault("suspensoes", {})


def suspensao_aberta(edital_id) -> Suspensao | None:
    """A suspensão sem retomada do Edital, ou `None` — no máximo uma (FR-9602)."""
    memoria = _memoria()
    chave = str(edital_id)
    if memoria is not None and chave in memoria:
        return memoria[chave]
    linha = _abertas().filter(edital_id=edital_id).values("desde", "numero").first()
    lida = Suspensao(linha["desde"], linha["numero"]) if linha else None
    if memoria is not None:
        memoria[chave] = lida
    return lida


def suspensoes_abertas(edital_ids) -> dict:
    """As suspensões abertas de vários Editais, numa consulta: `{edital_id: Suspensao}`.

    O Edital sem suspensão aberta não aparece no dicionário; quem lê usa `.get(id)`, que dá `None`.
    """
    ids = [e for e in edital_ids if e is not None]
    if not ids:
        return {}
    return {
        linha["edital_id"]: Suspensao(linha["desde"], linha["numero"])
        for linha in _abertas().filter(edital_id__in=ids).values("edital_id", "desde", "numero")
    }


def recusa_do_recebimento(suspensao: Suspensao | None) -> DomainError:
    """A recusa de abrir, gravar, anexar ou enviar, com a frase verdadeira (FR-9620).

    O código continua `registration_closed`, que é o que as telas e os clientes já tratam; muda a
    frase, que com as inscrições suspensas diz desde quando, e não só que a seleção não recebe.
    """
    if suspensao is None:
        return DomainError(
            "registration_closed", "Esta seleção não está recebendo inscrições.", 409
        )
    desde = timezone.localtime(suspensao.desde)
    return DomainError(
        "registration_closed",
        f"As inscrições desta seleção estão suspensas desde {desde:%d/%m/%Y}.",
        409,
    )
