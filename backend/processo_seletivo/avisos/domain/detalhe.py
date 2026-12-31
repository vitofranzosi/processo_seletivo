"""O detalhe técnico de uma tentativa, em palavras de quem atende (236).

Quem o escreve é `shared/correio.py`; o tipo do erro não diz nada a quem lê a tela.
"""


def recusou_o_destinatario(detalhe_tecnico):
    """A recusa foi do endereço de quem recebe, e não do remetente nem do conteúdo."""
    return detalhe_tecnico.startswith("SMTPRecipientsRefused")


def explicar(detalhe_tecnico):
    """O detalhe técnico em palavras: o tipo do erro não diz nada a quem atende."""
    if not detalhe_tecnico:
        return ""
    if "não se abriu" in detalhe_tecnico:
        return "O servidor de correio não respondeu."
    if "não se compôs" in detalhe_tecnico:
        return "O GPS não conseguiu montar a mensagem."
    codigo = next(
        (parte for parte in detalhe_tecnico.replace(":", " ").split() if parte.isdigit()), ""
    )
    if not recusou_o_destinatario(detalhe_tecnico) and "recusa" in detalhe_tecnico:
        # Remetente ou conteúdo: o problema é da mensagem do GPS, e não da caixa da pessoa.
        return f"O servidor recusou a mensagem do GPS, e não o endereço (resposta {codigo})."
    if "recusa definitiva" in detalhe_tecnico:
        return f"O servidor recusou o endereço em definitivo (resposta {codigo})."
    if "recusa temporária" in detalhe_tecnico:
        return f"O servidor adiou o recebimento (resposta {codigo})."
    if "caiu" in detalhe_tecnico:
        return "A conexão caiu no meio do envio."
    return "O servidor de correio não aceitou a mensagem."
