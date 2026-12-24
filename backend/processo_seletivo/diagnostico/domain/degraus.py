"""A situação dos degraus três e quatro da comunicação (223, FR-12535, FR-12546).

Os cinco degraus do parecer de 24/12/2026 são: configurado; conexão e autenticação; mensagem aceita
pelo servidor; recebimento confirmado; e entrada do candidato concluída. O primeiro, o segundo e o
quinto são verificações da `222`. **O terceiro e o quarto são a mensagem de teste, e moram aqui**:
dependem de um gesto de pessoa, e por isso não entram no catálogo, no veredito nem nas capacidades
(FR-12536; é a alternativa proposta da `Q-PAG-1`).

**Vale a mensagem mais recente, e não a melhor.** Um teste aceito na segunda e um recusado na
quarta dão falha: é o estado de agora.

Funções puras: recebem o teste já lido e devolvem nomes e frases. **As datas são escritas como
chegam**: quem as põe na hora de Brasília é a aplicação.
"""

from dataclasses import dataclass
from datetime import datetime

from processo_seletivo.diagnostico.domain import limites, nomes

# --- O desfecho do envio (contracts/mensagem-de-teste.md, §4) -----------------------------------
ACEITA = "aceita"
NAO_ACEITA = "nao-aceita"
ENVIOS = (ACEITA, NAO_ACEITA)

AUTENTICACAO = "autenticacao"
REMETENTE = "remetente"
DESTINATARIO = "destinatario"
CONEXAO = "conexao"
TEMPO_ESGOTADO = "tempo-esgotado"
OUTRA = "outra"
RECUSAS = (AUTENTICACAO, REMETENTE, DESTINATARIO, CONEXAO, TEMPO_ESGOTADO, OUTRA)

#: A classe da recusa dita em palavras. É o que a tela, o histórico e o relatório mostram: a
#: resposta do servidor de correio não é guardada nem mostrada, porque pode citar a conta técnica.
FRASE_DA_RECUSA = {
    AUTENTICACAO: "o servidor recusou a conta do sistema",
    REMETENTE: "o servidor recusou o remetente",
    DESTINATARIO: "o servidor recusou o destinatário",
    CONEXAO: "não foi possível conectar ao servidor",
    TEMPO_ESGOTADO: (
        f"o servidor não respondeu em {limites.TEMPO_DO_ENVIO.total_seconds():.0f} segundos"
    ),
    OUTRA: "o envio falhou. O detalhe está no registro do servidor",
}

# --- O recebimento informado (contracts/mensagem-de-teste.md, §5) -------------------------------
CAIXA_DE_ENTRADA = "caixa-de-entrada"
LIXO_ELETRONICO = "lixo-eletronico"
NAO_CHEGOU = "nao-chegou"
RECEBIMENTOS = (CAIXA_DE_ENTRADA, LIXO_ELETRONICO, NAO_CHEGOU)

ROTULO_DO_RECEBIMENTO = {
    CAIXA_DE_ENTRADA: "Chegou à caixa de entrada",
    LIXO_ELETRONICO: "Chegou ao lixo eletrônico",
    NAO_CHEGOU: "Não chegou",
}
_FRASE_DO_RECEBIMENTO = {
    CAIXA_DE_ENTRADA: "chegou à caixa de entrada",
    LIXO_ELETRONICO: "chegou ao lixo eletrônico",
    NAO_CHEGOU: "não chegou",
}
_SITUACAO_DO_RECEBIMENTO = {
    CAIXA_DE_ENTRADA: nomes.OPERACIONAL,
    LIXO_ELETRONICO: nomes.ATENCAO,
    NAO_CHEGOU: nomes.FALHA,
}

# --- Os nomes dos cinco degraus (FR-12532) ------------------------------------------------------
CONFIGURADO = "Configurado"
CONEXAO_E_AUTENTICACAO = "Conexão e autenticação"
MENSAGEM_ACEITA = "Mensagem aceita pelo servidor"
RECEBIMENTO_CONFIRMADO = "Recebimento confirmado"
ENTRADA_CONCLUIDA = "Entrada do candidato concluída"

#: O que cada um dos dois degraus de pessoa **não** prova (FR-12549).
LIMITE_DO_TERCEIRO = "Aceita pelo servidor não é entregue."
LIMITE_DO_QUARTO = "A caixa institucional não prova a entrega a outros provedores."


@dataclass(frozen=True)
class Teste:
    """A mensagem de teste mais recente, só com o que a situação precisa."""

    pedida_em: datetime
    envio: str
    recusa: str = ""
    recebimento: str = ""
    recebimento_em: datetime | None = None


@dataclass(frozen=True)
class Degrau:
    situacao: str
    evidencia: str
    quando: datetime | None = None
    # Só o quarto degrau alcança "confirmado por pessoa", e só com a mensagem na caixa de entrada.
    nivel: str = ""


def vale(teste: Teste, agora: datetime) -> bool:
    """Um teste vale por sete dias a contar do pedido (FR-12546)."""
    return agora - teste.pedida_em <= limites.VALIDADE_DO_TESTE


def _dia(instante: datetime) -> str:
    return f"{instante:%d/%m/%Y}"


def _dia_e_hora(instante: datetime) -> str:
    return f"{instante:%d/%m/%Y, %H:%M}"


def dos_testes(teste: Teste | None, *, agora: datetime, correio_entrega: bool):
    """`(terceiro, quarto)` — a tabela do data-model, §2, linha a linha."""
    if not correio_entrega:
        return (
            Degrau(
                nomes.NAO_CONFIGURADO,
                "O correio deste ambiente não entrega mensagens: não há o que testar.",
            ),
            Degrau(nomes.NAO_VERIFICADO, "Sem mensagem de teste, não há recebimento a informar."),
        )
    if teste is None:
        return (
            Degrau(nomes.NAO_VERIFICADO, "Nenhuma mensagem de teste foi enviada."),
            Degrau(nomes.NAO_VERIFICADO, "Nenhum teste aceito e válido."),
        )
    if not vale(teste, agora):
        dias = limites.VALIDADE_DO_TESTE.days
        return (
            Degrau(
                nomes.NAO_VERIFICADO,
                f"O último teste foi em {_dia(teste.pedida_em)}. Um teste vale por {dias} dias.",
                teste.pedida_em,
            ),
            Degrau(nomes.NAO_VERIFICADO, "Nenhum teste aceito e válido."),
        )
    if teste.envio != ACEITA:
        frase = FRASE_DA_RECUSA.get(teste.recusa, FRASE_DA_RECUSA[OUTRA])
        return (
            Degrau(nomes.FALHA, f"Não aceita: {frase}.", teste.pedida_em),
            Degrau(nomes.NAO_VERIFICADO, "Nenhum teste aceito e válido."),
        )
    terceiro = Degrau(
        nomes.OPERACIONAL,
        f"Aceita pelo servidor em {_dia_e_hora(teste.pedida_em)}.",
        teste.pedida_em,
        nomes.TESTADO,
    )
    if teste.recebimento not in RECEBIMENTOS:
        return terceiro, Degrau(nomes.NAO_VERIFICADO, "Aguarda o recebimento de quem pediu.")
    quando = teste.recebimento_em
    informado = f", em {_dia_e_hora(quando)}" if quando else ""
    return terceiro, Degrau(
        _SITUACAO_DO_RECEBIMENTO[teste.recebimento],
        f"Quem pediu informou que a mensagem {_FRASE_DO_RECEBIMENTO[teste.recebimento]}"
        f"{informado}.",
        quando,
        nomes.CONFIRMADO_POR_PESSOA if teste.recebimento == CAIXA_DE_ENTRADA else "",
    )
