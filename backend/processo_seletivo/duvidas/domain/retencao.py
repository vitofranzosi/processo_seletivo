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
#: Quanto tempo sem envio encerra a conversa da sessão. Antes do corte, para que a chave de uma
#: conversa cujas trocas já saíram nunca volte a gravar, recomeçando a ordem (D-003); o dia a mais
#: cobre a pergunta feita no último instante e gravada depois de o modelo responder.
VALIDADE_DA_CONVERSA = CORTE - timedelta(days=1)


def conversa_encerrada(ultimo_envio: str, hoje: date) -> bool:
    """Se a conversa da sessão, com o último envio neste dia (ISO), já não continua."""
    try:
        return hoje - date.fromisoformat(ultimo_envio) >= VALIDADE_DA_CONVERSA
    except (TypeError, ValueError):
        return False
