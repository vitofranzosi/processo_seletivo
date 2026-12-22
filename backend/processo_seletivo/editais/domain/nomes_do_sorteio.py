"""Os nomes dos dados do sorteio, uma vez só (207, FR-11140, FR-11141).

**Eram quatro tabelas**, e por isso divergiram: os templates da composição, a Retificação, "O que
mudou" e uma terceira posição que `CAMPOS_DO_METODO` tinha, lida pela Revisão. O mesmo número do
concurso se chamava "Ocorrência que fixará a semente", "Ocorrência" e, no documento, nada. O usuário
decidiu, em 22/12/2026, um nome por dado em todas as telas de uma vez.

**Mora no domínio dos Editais** porque a condução do sorteio, as publicações e o assistente de
dúvidas também a leem, e nenhum deles pode importar a interface (035, FR-521).

**O documento não a lê** (FR-11143). Ele tem a redação dele, e a redação 1 — a que prova o documento
antigo — continua com os rótulos de `CAMPOS_DO_METODO`.
"""

SORTEIO_DO_EDITAL = "Sorteio deste Edital"
SORTEIO_PROPRIO = "Sorteio próprio deste marco"

#: O nome de cada dado, pelo caminho dele dentro do método.
NOMES = {
    "algorithm": "Algoritmo do sorteio",
    "source": "Fonte dos números",
    "occurrence": "Número do concurso",
    "occurrenceAt": "Quando a extração acontece",
    "derivation": "Como o concurso é escolhido",
    "normalization/rule": "Formação da semente",
    "normalization/text": "Formação da semente, como se publica",
    "substitutionRule/rule": "Se a extração faltar",
    "substitutionRule/text": "Se a extração faltar, como se publica",
    "qualifyingStageId": "Etapa que habilita a participar do sorteio",
}

#: O rótulo de cada opção das listas fechadas. Valor sem rótulo aqui se mostra como é: o algoritmo e
#: a fonte são nomes próprios.
OPCOES = {
    "normalization/rule": {
        "DIGITOS_EM_SEQUENCIA": "Os dígitos do resultado, na ordem em que aparecem",
        "TEXTO_LITERAL": "O texto do resultado, tal como aparece",
    },
    "substitutionRule/rule": {
        "OCORRENCIA_SEGUINTE_DA_MESMA_FONTE": "Vale a extração seguinte da mesma fonte",
    },
}


def nome(campo):
    """O nome do dado. O par `{rule, text}` pedido inteiro é o da frase, que é a que se lê."""
    return NOMES.get(campo) or NOMES[f"{campo}/text"]


def rotulo_da_opcao(campo, valor):
    return OPCOES.get(campo, {}).get(valor, valor)


def sorteio_do_marco(marco):
    """Como a mensagem chama o sorteio próprio, nomeando o marco (FR-11116)."""
    return f"Sorteio próprio do marco {marco}"


def campos_com_prefixo(*, com_habilitacao):
    """`(drawMethod/<campo>, nome)` de cada dado, na ordem das telas."""
    return [
        (f"drawMethod/{campo}", rotulo)
        for campo, rotulo in NOMES.items()
        if com_habilitacao or campo != "qualifyingStageId"
    ]
