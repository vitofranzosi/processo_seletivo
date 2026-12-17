"""Distribuir exige que o conjunto de inscrições já esteja fechado (E2E-017).

**O que a regra impede.** A distribuição parte das inscrições **submetidas até agora**, e nada a
liga ao prazo: distribuir com o período aberto reparte um conjunto que ainda cresce, e quem se
inscrever em seguida não é alcançado por ato nenhum. A pessoa não some — a participação da Etapa é
todas as submetidas, então ela aparece como participante sem conclusão e fica retida —, mas fica
esperando que alguém repare e volte à tela.

**Por que é invariante, e não aviso.** A alternativa a fechar o conjunto seria distribuição
incremental: cada inscrição nova entrando numa fila de pendência com dono. Isso é capacidade nova,
e ninguém a pediu. Enquanto ela não existir, a única forma de o sistema não produzir candidato sem
avaliador é recusar o ato que o produz — e recusar cedo, dizendo por quê.

**Onde a regra corre.** Nos três pontos, e não só nos dois que a tela usa: a distribuição manual,
a proposta do rodízio e **a confirmação dela**. A proposta recusa para não convidar a presidência
a montar o que será negado; a confirmação recusa porque é ela que grava, e regra que decide
direito precisa correr no caminho que produz o efeito — a assinatura da proposta carrega os pares
inscrição–membro e nada diz sobre o prazo, de modo que uma Retificação que reabra as inscrições
entre ver e confirmar deixaria a proposta válida sobre um conjunto que voltou a crescer.

**A ausência de prazo não é prazo aberto.** Edital sem Evento designado não recebe inscrição por
este sistema, e não há o que esperar: a regra não se aplica, e distribuir é admitido.

**A relação do sorteio parte do mesmo fato, e passou a esperar pelo mesmo fechamento** (021, US1).
Ela é o compromisso do universo: congelada com o período correndo, deixava de fora quem se
inscrevesse depois, e a única saída era um segundo ato público — a relação sucessora, com motivo
escrito — para corrigir o primeiro. A regra é a mesma, e por isso mora num lugar só; o que muda é
o que o ato deixaria para trás, e é isso que `consequencia` diz.
"""

from django.utils import timezone

from processo_seletivo.inscricoes.domain.periodo import (
    ABERTO,
    FUTURO,
    SUSPENSO,
    periodo_de_inscricoes,
)
from processo_seletivo.shared.api.problems import DomainError

# As situações em que ainda pode chegar inscrição. `ENCERRADO` e `NAO_DESIGNADO` não podem
# receber mais nada — a primeira porque o prazo passou, a segunda porque nunca houve prazo aqui.
# **A suspensa também** (194, FR-9660): ela não recebe agora, mas a retomada a devolve até o
# término publicado, e quem se inscrevesse depois ficaria fora do que fosse feito durante ela.
EM_CURSO = frozenset({ABERTO, FUTURO, SUSPENSO})


# **A saída, e não só o obstáculo.** A recusa dizia até quando esperar e parava aí: quem precisa
# começar o trabalho antes do prazo lia "não pode" sem saber por onde sair, e o ato que o nome
# sugere — Encerrar — é outro, mais amplo e irreversível. Alterar prazo publicado é Retificação,
# e é a única porta.
SAIDA = (
    "Antecipar o término publicado é ato de Retificação; encerrar o Edital é outro ato, mais "
    "amplo e irreversível."
)


def conjunto_fechado(conteudo, agora, *, suspensao):
    """O conjunto de inscrições deste Edital ainda pode crescer?"""
    return periodo_de_inscricoes(conteudo, agora, suspensao=suspensao).estado not in EM_CURSO


#: O que cada ato deixaria para trás, dito na recusa dele. A distribuição é o caso original.
DISTRIBUIR = "Distribuir agora deixaria sem avaliador quem se inscrever depois."
CONGELAR_A_RELACAO = (
    "Congelar a relação agora deixaria fora do sorteio quem se inscrever depois; publique-a "
    "depois do término."
)


def recusa_por_inscricoes_em_curso(conteudo, agora, *, suspensao, consequencia=DISTRIBUIR):
    """A recusa, ou `None` — e ela diz **quando** o conjunto fecha, não só que está aberto.

    Quem distribui está tentando começar o trabalho da comissão. Dizer "não pode" sem dizer até
    quando esperar transformaria a regra em obstáculo sem saída aparente.
    """
    periodo = periodo_de_inscricoes(conteudo, agora, suspensao=suspensao)
    if periodo.estado not in EM_CURSO:
        return None
    if periodo.estado == SUSPENSO:
        # A suspensão tem saída própria, e o ato de agora não é nenhuma delas (194, FR-9659): a
        # recusa diz desde quando, e os três caminhos — retomar, esperar o término, ou cancelar se a
        # interrupção for definitiva.
        desde = timezone.localtime(periodo.suspensa_desde)
        return DomainError(
            "inscricoes_suspensas",
            f"As inscrições estão suspensas desde {desde:%d/%m/%Y}, e a suspensão pode ser "
            f"retomada. {consequencia} Retome as inscrições, espere o término publicado ou, se a "
            "interrupção for definitiva, cancele o Edital.",
            409,
        )
    if periodo.estado == FUTURO:
        detalhe = "O período de inscrições ainda não começou"
    elif periodo.fim is not None:
        # **No fuso institucional, e não no que o instante carrega.** O período vem do conteúdo
        # publicado, onde o instante é materializado em UTC: formatá-lo direto anunciava um
        # término três horas à frente do real, e a presidência concluía que precisava esperar o
        # triplo do que precisava. A página pública, no mesmo instante, exibia a hora certa — é o
        # sistema divergindo de si mesmo sobre o mesmo prazo (E2E17-006).
        detalhe = (
            f"As inscrições ficam abertas até {timezone.localtime(periodo.fim):%d/%m/%Y às %H:%M}"
        )
    else:
        detalhe = "As inscrições estão abertas e o Edital não declarou término"
    return DomainError(
        "inscricoes_em_curso",
        f"{detalhe}. {consequencia} {SAIDA}",
        409,
    )
