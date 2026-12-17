"""Quando as inscrições estão abertas — lido do conteúdo publicado, e de mais nada.

A regra vive aqui, e não na view, porque ela decide direito: quem chega antes do início não pode
começar, e quem chega depois do fim não pode enviar. As duas telas do portal e a camada de
aplicação leem daqui, de modo que a resposta seja a mesma nos três lugares.

Nada procura texto em `type` ou `description`. O Evento designado se diz designado, e é isso que
torna a situação uma leitura em vez de um palpite sobre o que alguém digitou (FR-002).
"""

from dataclasses import dataclass
from datetime import datetime

from django.utils.dateparse import parse_datetime

from processo_seletivo.editais.domain.cronograma import CANCELADO
from processo_seletivo.inscricoes.domain.suspensao import Suspensao

FUTURO, ABERTO, ENCERRADO, NAO_DESIGNADO = "futuro", "aberto", "encerrado", "nao-designado"
# **O quinto estado** (194, FR-9621): há suspensão das inscrições sem retomada, e o término vigente
# não passou. Não recebe — não é aberto — e não fecha o conjunto — não é encerrado: a suspensão
# pode ser retomada, e quem se inscreveria depois ficaria de fora de uma distribuição feita agora.
SUSPENSO = "suspenso"


@dataclass(frozen=True)
class Periodo:
    estado: str
    inicio: datetime | None = None
    fim: datetime | None = None
    # O período declarado cancelado no conteúdo publicado. O estado dele é `ENCERRADO` — não
    # recebe mais nada —, e a marca existe para quem o diz não escrever "encerradas em" com uma
    # data que ainda não chegou.
    cancelado: bool = False
    # Desde quando o recebimento está parado por ato (194). Preenchido no estado `SUSPENSO` e, pela
    # `QE-2` da 194, também no `ENCERRADO` em que o término publicado passou com a suspensão aberta:
    # a frase diz as duas coisas, e não só "encerradas" (FR-9674).
    suspensa_desde: datetime | None = None
    # A suspensão nasceu antes do início publicado (FR-9672): a frase não diz "suspensas desde"
    # sobre um recebimento que nunca começou.
    antes_da_abertura: bool = False

    @property
    def aberto(self) -> bool:
        return self.estado == ABERTO

    @property
    def designado(self) -> bool:
        return self.estado != NAO_DESIGNADO


def evento_designado(conteudo: dict) -> dict | None:
    return next(
        (
            evento
            for evento in conteudo.get("schedule") or []
            if isinstance(evento, dict) and evento.get("isRegistrationPeriod")
        ),
        None,
    )


def periodo_de_inscricoes(
    conteudo: dict, agora: datetime, *, suspensao: Suspensao | None
) -> Periodo:
    """Quatro estados e uma ausência — o quarto, `SUSPENSO`, desde a 194.

    A ausência não é um quarto estado da inscrição: é o Edital que não recebe inscrição por este
    sistema, e a página simplesmente não fala de prazo.

    Sem término declarado o período segue aberto, porque é o que o Evento diz — inventar um
    fechamento seria o sistema criando prazo que o Edital não fixou.

    **O período declarado cancelado está encerrado, quaisquer que sejam as datas** (RC-119,
    decidido pelo usuário em 28/09 — `doc/registro-pre-piloto-2026-09-28.md`). A régua lia só as
    datas, e o período marcado `CANCELADO` continuava recebendo inscrição. O `CANCELADO` é a única
    declaração do Evento, e prevalece sobre a derivação (045, `FR-736`); aqui, que é a regra do
    recebimento, ele passa a prevalecer também. Encerrado, e não um quinto estado: a pergunta que a
    régua responde é se ainda pode chegar inscrição, e a resposta é a mesma do prazo vencido — a
    distribuição e a relação do sorteio, que esperam o conjunto fechar, leem daqui.

    **A suspensão é obrigatória, e sem padrão** (194, FR-9622, T-003). Ela é a suspensão *aberta*
    do Edital, ou `None`. Um parâmetro opcional deixaria cada chamador esquecido lendo "aberto"
    com o recebimento parado — exatamente o defeito que a suspensão existe para evitar —;
    obrigatório, o esquecimento é `TypeError`, e a suíte o acusa. Os `None` sem consulta são
    declarados, cada um com o porquê: o da validação do conteúdo, cujas conferências são sobre as
    datas declaradas, e não sobre o recebimento; e os da janela do documento de identificação do
    CPF coincidente (`coincidencias/`), pela `QE-6` da 194, provisória.
    """
    base = _pelas_datas(conteudo, agora)
    # A suspensão vale a partir do instante do ato (FR-9601): quem pergunta pelo período num
    # instante anterior a ela lê o período de então.
    if suspensao is None or suspensao.desde > agora:
        return base
    if base.cancelado or base.estado == NAO_DESIGNADO:
        return base
    if base.estado in (FUTURO, ABERTO):
        antes = base.inicio is not None and suspensao.desde < base.inicio
        return Periodo(
            SUSPENSO,
            base.inicio,
            base.fim,
            suspensa_desde=suspensao.desde,
            antes_da_abertura=antes,
        )
    # Término vigente passado com a suspensão aberta (`QE-2` da 194): o período fica encerrado na
    # data publicada, que continua a fonte única do fim; a marca diz por que não houve retomada.
    return Periodo(ENCERRADO, base.inicio, base.fim, suspensa_desde=suspensao.desde)


def _pelas_datas(conteudo: dict, agora: datetime) -> Periodo:
    """O período só pelo conteúdo publicado — a régua de antes da 194."""
    designado = evento_designado(conteudo)
    if designado is None:
        return Periodo(NAO_DESIGNADO)
    inicio = parse_datetime(designado.get("startAt") or "")
    fim = parse_datetime(designado.get("endAt") or "") if designado.get("endAt") else None
    if designado.get("status") == CANCELADO:
        return Periodo(ENCERRADO, inicio, fim, cancelado=True)
    if inicio is not None and agora < inicio:
        return Periodo(FUTURO, inicio, fim)
    if fim is not None and agora > fim:
        return Periodo(ENCERRADO, inicio, fim)
    return Periodo(ABERTO, inicio, fim)


# Os estados do Edital que admitem receber inscrição. Publicado, e só. Encerrado e cancelado
# continuam **consultáveis** — o ato publicado não se apaga —, mas consultar e receber são
# decisões diferentes, e confundi-las faria o sistema convidar alguém a se inscrever no que não
# existe mais.
ESTADOS_QUE_RECEBEM = frozenset({"PUBLICADO"})


def edital_recebe_inscricoes(status: str) -> bool:
    return status in ESTADOS_QUE_RECEBEM


def recebe_inscricoes(*, status: str, conteudo: dict, agora, suspensao: Suspensao | None) -> bool:
    """A pergunta inteira: este Edital, agora, aceita alguém começando uma inscrição?

    Duas condições independentes, e é a independência que importa: o período pode estar aberto
    num Edital cancelado, e o Edital pode estar publicado fora do período. Só as duas juntas
    autorizam (FR-019). A suspensão entra pelo período, e não como terceira condição: suspenso não
    é aberto (194, FR-9620).
    """
    return (
        edital_recebe_inscricoes(status)
        and periodo_de_inscricoes(conteudo, agora, suspensao=suspensao).aberto
    )


def admite_cancelamento(*, status: str, periodo: Periodo) -> bool:
    """A titular pode cancelar a inscrição enviada (190), agora?

    Até a 194 era a mesma régua do envio. Com a suspensão, deixa de ser (`Q-SUS-6` da 194,
    FR-9634): uma suspensão que bloqueasse o cancelamento prenderia a pessoa a uma inscrição num
    certame parado. Por isso o período `SUSPENSO` admite, e o `ENCERRADO` — inclusive o que passou o
    término com a suspensão aberta — continua não admitindo.
    """
    return edital_recebe_inscricoes(status) and periodo.estado in (ABERTO, SUSPENSO)
