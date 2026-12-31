"""Por quanto tempo fica cada pergunta da página pública (258).

**Um lugar só** (FR-16202): daqui saem o corte da limpeza, a mensagem ao candidato e a frase da
gestão. **O prazo é proposta ao encarregado de dados, e não prazo aprovado** (`RA-3`): aprovado
outro, muda-se este número, e tudo o que dele depende muda junto.
"""

from datetime import date, timedelta

#: O que se diz ao candidato: "por até".
PRAZO = timedelta(days=90)
#: Quando a limpeza alcança a interação. O dia de folga é o intervalo da rotina, que é diária: sem
#: ele, uma interação poderia ficar até 91 dias (D-004).
CORTE = PRAZO - timedelta(days=1)
#: Quanto dura uma conversa da sessão, contada do começo. Menos que o corte: a primeira troca dela
#: só sai depois, e a mesma chave nunca volta a gravar com a ordem recomeçada (D-003). O dia a mais
#: cobre a pergunta feita no último instante e gravada depois de o modelo responder.
VALIDADE_DA_CONVERSA = CORTE - timedelta(days=1)


def conversa_encerrada(inicio: str, hoje: date) -> bool:
    """Se a conversa da sessão, começada neste dia (ISO), já não continua."""
    try:
        return hoje - date.fromisoformat(inicio) >= VALIDADE_DA_CONVERSA
    except (TypeError, ValueError):
        return False
