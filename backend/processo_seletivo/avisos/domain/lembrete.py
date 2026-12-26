"""O lembrete da convocação: quando ele sai, até quando vale, e o que diz (213, seção A).

**O dia conta no calendário de Brasília, e não em blocos de 24 horas** (Q-LN-2). O vencimento às
23h59 e o de madrugada, no mesmo dia, têm o mesmo lembrete: às 9h do segundo dia antes. Quarenta e
oito horas exatas o mandariam à meia-noite quase sempre.

**É do vencimento, e não da pessoa.** Prazo corrigido é outro prazo, com outro lembrete.

Funções puras: nada aqui lê relógio, `settings` ou banco.
"""

from dataclasses import dataclass
from datetime import datetime, time, timedelta

from processo_seletivo.avisos.domain.convocacao import COMO_ENTRAR, PRAZO
from processo_seletivo.avisos.domain.mensagem import linha_do_atendimento
from processo_seletivo.avisos.domain.pendencia import NAO_E_A_CONVOCACAO, bloco_dos_documentos
from processo_seletivo.avisos.domain.variaveis import escapar
from processo_seletivo.convocacao.domain.o_que_fazer import SE_NAO_FOR_O_SEU_CASO
from processo_seletivo.convocacao.domain.prazo_apresentado import PRAZO_CURTO

HORA = time(9)
DIAS_ANTES = 2
#: Mais perto do vencimento que isto, o lembrete atrasado já não ajuda (Q-LN-3).
FOLGA_MINIMA = timedelta(hours=12)

REQUERIMENTO = "Requerimento de Matrícula"
SE_JA_ENTREGOU = "Se você já entregou como a comissão indicou, desconsidere esta parte."


# --- O horário ------------------------------------------------------------------------------------


def as_nove(dia, fuso):
    return datetime.combine(dia, HORA, tzinfo=fuso)


def previsto_para(vencimento, fuso):
    """Às 9h do segundo dia antes do dia local do vencimento."""
    return as_nove(vencimento.astimezone(fuso).date() - timedelta(days=DIAS_ANTES), fuso)


def ultimo_instante(vencimento):
    return vencimento - FOLGA_MINIMA


def prazo_curto(vencimento, comunicada_em):
    """Menos de dois dias entre a comunicação e o vencimento: a convocação acabou de chegar."""
    return vencimento - comunicada_em < PRAZO_CURTO


def cabe(vencimento, comunicada_em, fuso):
    """Se este prazo tem lembrete (FR-11704).

    Dois dias de prazo ao menos, e a comunicação dele em **dia anterior** ao do lembrete: no mesmo
    dia, a convocação acabou de chegar. É o dia, e não 24 horas corridas, que tirariam o lembrete de
    toda convocação de três dias comunicada depois das 9h.
    """
    return (
        not prazo_curto(vencimento, comunicada_em)
        and comunicada_em.astimezone(fuso).date() < previsto_para(vencimento, fuso).date()
    )


def na_janela(vencimento, *, agora, fuso):
    return previsto_para(vencimento, fuso) <= agora <= ultimo_instante(vencimento)


# --- O que falta ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Faltas:
    """O que a pessoa ainda precisa fazer nesta chamada. Vazio, a vez não é dela."""

    #: Os quatro são `domain/pendencia.Pendente`, com o nome publicado.
    a_enviar: tuple = ()
    #: O que o portal não recebeu de quem a comissão mandou atender noutro lugar (214): pode ter
    #: chegado lá, e por isso não se afirma que falta.
    nao_recebidos: tuple = ()
    a_corrigir: tuple = ()
    #: O que só se deve em certo caso, com a condição publicada no nome.
    se_for_o_caso: tuple = ()
    requerimento: bool = False
    #: O que falta se leva, e não se envia (217): só o que a comissão recusou entra em `a_corrigir`.
    a_levar: bool = False
    local: str = ""

    def __bool__(self):
        return bool(
            self.a_enviar
            or self.nao_recebidos
            or self.a_corrigir
            or self.se_for_o_caso
            or self.requerimento
        )

    @property
    def certas(self):
        """O que falta sem dúvida: documento a enviar ou a corrigir, ou o Requerimento."""
        return bool(self.a_enviar or self.a_corrigir or self.requerimento)


def secoes(faltas, *, a_enviar="Falta enviar:", nao_recebidos="Pelo portal ainda não recebemos:"):
    """Os parágrafos do que falta: um título e uma lista por espécie (UX-3301)."""
    partes = []
    itens = [bloco_dos_documentos(faltas.a_enviar)] if faltas.a_enviar else []
    if faltas.requerimento:
        itens.append(f"- {REQUERIMENTO}")
    if itens:
        partes += [a_enviar, "\n".join(itens)]
    if faltas.a_corrigir:
        partes.append("Falta levar pessoalmente:" if faltas.a_levar else "Falta corrigir:")
        partes.append(bloco_dos_documentos(faltas.a_corrigir))
        if faltas.a_levar and faltas.local:
            partes.append(f"Onde: {faltas.local.rstrip('.')}.")
    if faltas.nao_recebidos:
        partes += [nao_recebidos, bloco_dos_documentos(faltas.nao_recebidos), SE_JA_ENTREGOU]
    if faltas.se_for_o_caso:
        partes += [
            "Só se for o seu caso:",
            bloco_dos_documentos(faltas.se_for_o_caso),
            SE_NAO_FOR_O_SEU_CASO,
        ]
    return partes


def _o_que_falta(faltas):
    """*"faltam documentos e o Requerimento de Matrícula"*: o que o assunto diz (UX-3300)."""
    certos = len(faltas.a_enviar) + len(faltas.a_corrigir)
    if certos and faltas.requerimento:
        documentos = "um documento" if certos == 1 else "documentos"
        return f"faltam {documentos} e o {REQUERIMENTO}"
    if certos:
        return "falta um documento" if certos == 1 else "faltam documentos"
    if faltas.requerimento:
        return f"falta o {REQUERIMENTO}"
    return "pode faltar documento"


def compor(*, instituicao, assinatura, edital, faltas, prazo, link, atendimento):
    """O assunto e o corpo finais, com as chaves escapadas para o despacho (`066`).

    `prazo` é o `PrazoApresentado` da `121`. **Sem contagem de dias**: o e-mail fica na caixa.
    """
    assunto = (
        f"{instituicao} · {edital}: {_o_que_falta(faltas)} da sua convocação, prazo até "
        f"{prazo.data_curta}"
    )
    corpo = "\n\n".join(
        [
            f"Este é um lembrete da sua convocação no {edital}. "
            + (
                "Ainda falta o que está abaixo."
                if faltas.certas
                else "Pode faltar documento."
                if faltas.nao_recebidos
                else "Pode faltar documento, se for o seu caso."
            ),
            *secoes(faltas),
            f"{PRAZO} até {prazo.por_extenso}.",
            f"Veja a sua convocação e como atender: {link}",
            COMO_ENTRAR,
            f"—\n{NAO_E_A_CONVOCACAO}\n"
            f"{linha_do_atendimento(atendimento)}"
            "\n"
            f"{assinatura} — Seleções\n"
            "Esta mensagem é automática; não responda.",
        ]
    )
    return escapar(assunto), escapar(corpo)


__all__ = [
    "Faltas",
    "REQUERIMENTO",
    "as_nove",
    "cabe",
    "compor",
    "na_janela",
    "prazo_curto",
    "previsto_para",
    "secoes",
    "ultimo_instante",
]
