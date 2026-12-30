"""As falhas de uma conversa com o serviço, com código e motivo (252, FR-15609).

**O motivo nunca repete o que foi enviado ou recebido** — nem o corpo, nem os cabeçalhos, nem a
credencial: ele é escrito aqui, e o que vem do serviço é só o código HTTP e o tipo do erro.
"""

# Os cinco que a `071` já gravava como estado da troca. A grafia é a mesma de propósito.
RESPOSTA_MALFORMADA = "RESPOSTA_MALFORMADA"
INDISPONIVEL = "INDISPONIVEL"
TEMPO_ESGOTADO = "TEMPO_ESGOTADO"
LIMITE_DO_SERVICO = "LIMITE_DO_SERVICO"
ORCAMENTO_ESGOTADO = "ORCAMENTO_ESGOTADO"

# Os que a administração precisa distinguir, porque a ação é outra. Na troca de quem pergunta, todos
# viram `INDISPONIVEL`: para ele, o assistente não respondeu.
CHAVE_RECUSADA = "CHAVE_RECUSADA"
MODELO_NAO_LIBERADO = "MODELO_NAO_LIBERADO"
PEDIDO_NAO_ACEITO = "PEDIDO_NAO_ACEITO"
REDIRECIONAMENTO = "REDIRECIONAMENTO"
CHAVE_ILEGIVEL = "CHAVE_ILEGIVEL"
SUSPENSO = "SUSPENSO"
NAO_CONFIGURADO = "NAO_CONFIGURADO"


class FalhaDoServico(Exception):
    """Uma falha da chamada, com o código do estado que ela produz."""

    def __init__(self, codigo: str, motivo: str, provedor: str = ""):
        super().__init__(f"{codigo}: {motivo}")
        self.codigo = codigo
        self.motivo = motivo
        self.provedor = provedor
