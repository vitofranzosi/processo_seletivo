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

    **A convocação que chega depois do horário também não tem**: o segundo dia antes já tinha
    começado, e o lembrete sairia um minuto depois da própria convocação.
    """
    return (
        not prazo_curto(vencimento, comunicada_em)
        and previsto_para(vencimento, fuso) > comunicada_em
    )


def na_janela(vencimento, *, agora, fuso):
    return previsto_para(vencimento, fuso) <= agora <= ultimo_instante(vencimento)


# --- O que falta ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Faltas:
    """O que a pessoa ainda precisa fazer nesta chamada. Vazio, a vez não é dela."""

    #: Os três são `domain/pendencia.Pendente`, com o nome publicado.
    a_enviar: tuple = ()
    a_corrigir: tuple = ()
    #: O que só se deve em certo caso, com a condição publicada no nome.
    se_for_o_caso: tuple = ()
    requerimento: bool = False
    #: O que falta se leva, e não se envia (217): só o que a comissão recusou entra em `a_corrigir`.
    a_levar: bool = False
    local: str = ""

    def __bool__(self):
        return bool(self.a_enviar or self.a_corrigir or self.se_for_o_caso or self.requerimento)


#: Os títulos que o aviso de pendência procura no texto congelado, para saber se ele envelheceu.
SE_FOR_O_CASO = "Só se for o seu caso:"
TAMBEM_FALTA = "Também falta enviar:"


def secoes(faltas, *, a_enviar="Falta enviar:"):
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
    if faltas.se_for_o_caso:
        partes += [
            SE_FOR_O_CASO,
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
    return "pode faltar um documento"


def compor(*, instituicao, assinatura, edital, faltas, prazo, link, atendimento):
    """O assunto e o corpo finais, com as chaves escapadas para o despacho (`066`).

    `prazo` é o `PrazoApresentado` da `121`. **Sem contagem de dias**: o e-mail fica na caixa.
    """
    assunto = (
        f"{instituicao} · {edital}: {_o_que_falta(faltas)} da sua convocação, prazo até "
        f"{prazo.data_curta}"
    )
    so_se_for_o_caso = not (faltas.a_enviar or faltas.a_corrigir or faltas.requerimento)
    corpo = "\n\n".join(
        [
            f"Este é um lembrete da sua convocação no {edital}. "
            + (
                "Pode faltar documento, se for o seu caso."
                if so_se_for_o_caso
                else "Ainda falta o que está abaixo."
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
    "SE_FOR_O_CASO",
    "TAMBEM_FALTA",
    "as_nove",
    "cabe",
    "compor",
    "na_janela",
    "prazo_curto",
    "previsto_para",
    "secoes",
    "ultimo_instante",
]
