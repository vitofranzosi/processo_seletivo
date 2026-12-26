"""A matriz de cobertura operacional como guardião (196, FR-9810, R-013, SC-3610).

Cada natureza que a derivação do andamento ou Minhas atividades emite tem aqui as linhas da
matriz de cobertura (`specs/196-…/matriz-de-cobertura.md`) que ela cobre e a decisão: em que grupo
da página ela entra, ou por que fica fora. **Natureza nova sem entrada reprova a suíte** — é o
que impede a lacuna da auditoria de 17/12 de voltar: um ato que o GPS sabe que é de alguém e que
nenhuma lista pessoal cobra.

O registro é a guarda; a matriz em Markdown é o documento de leitura. Um teste que lesse a tabela
de texto quebraria na primeira reformatação (a lição da varredura de vocabulário).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Cobertura:
    linhas: tuple
    decisao: str


ENTRA = "entra em Minhas atividades, pela base de quem a pratica"

#: Da derivação do andamento (`andamento.py`; a fase de cada uma em `centro._DA_NATUREZA`).
DA_DERIVACAO = {
    "relacao": Cobertura(("15", "40", "41", "42"), ENTRA),
    "semente": Cobertura(("43", "44", "45"), ENTRA),
    "sorteio": Cobertura(("46", "47"), ENTRA),
    "ordem": Cobertura(("48", "49", "50"), ENTRA),
    "corte": Cobertura(("51", "52", "53"), ENTRA),
    "apuracao": Cobertura(("54", "55"), ENTRA),
    "resultado": Cobertura(("61", "62", "63", "64", "65"), ENTRA),
    "convocacao": Cobertura(
        (
            "56",
            "57",
            "58",
            "59",
            "70",
            "71",
            "72",
            "72a",
            "73",
            "75",
            "76",
            "77",
            "80a",
            "80b",
            "80c",
        ),
        ENTRA,
    ),
    "conferir": Cobertura(("74",), ENTRA),
    "validade": Cobertura(("79", "80"), ENTRA),
    "formalizacao": Cobertura(("82", "83", "84"), ENTRA),
    # Antes de distribuir, quando ninguém está alocado à Etapa com inscrição sem avaliador (18/12).
    "alocar": Cobertura(("9",), ENTRA),
    "distribuir": Cobertura(("14", "25"), ENTRA),
    "avaliar": Cobertura(
        ("23",), "entra pela carga da Mesa, e não pela derivação (D-003 da `160`)"
    ),
    "consolidar": Cobertura(("26", "27", "29"), ENTRA),
    "reavaliar": Cobertura(("28",), ENTRA),
    "etapa": Cobertura(("16", "18", "19"), ENTRA),
    "avisar": Cobertura(("30", "31", "32"), ENTRA),
    "agenda": Cobertura(("34", "35", "37"), ENTRA),
    "publicar_etapa": Cobertura(("38", "39"), ENTRA),
    # A publicação das inscrições devida, decidida pelo usuário em 18/12 (D-007 da `148`, revista).
    "publicar_inscricoes": Cobertura(("20", "21", "22"), ENTRA),
    "recurso": Cobertura(
        ("67",), "entra pela leitura da `104`, com o número que o Centro mostra (R-020)"
    ),
    "instruir": Cobertura(("67a",), ENTRA),
}

#: Do que Minhas atividades lê fora da derivação do Edital.
DA_PAGINA = {
    "coincidencia_cpf": Cobertura(("17",), ENTRA),
    "edital": Cobertura(("1", "2", "3", "4", "7"), "entra pela leitura da `104` (R-006)"),
    "retificacao": Cobertura(("10", "11", "12", "13"), "entra pela leitura da `104` (R-006)"),
    "recursos": Cobertura(("67",), "entra pela leitura da `104` (R-006)"),
    "processo_comissao": Cobertura(("8",), ENTRA),
    "processo_encerrar": Cobertura(("86",), ENTRA),
    "comunicado": Cobertura(
        ("87",),
        "entra pela leitura dos rascunhos da unidade, onde a chave dos comunicados está ligada "
        "(FR-9402 da `192`, revista em 18/12)",
    ),
}

#: As linhas da matriz que ficam fora da página, de propósito, e por quê (FR-9835).
FORA = {
    "5": "está com outra pessoa (MA-2)",
    "6": "a publicação do primeiro Edital já ativa o Processo: não há ativação pendente a cobrar",
    "24": "está com outra pessoa (MA-2)",
    "33": "repete a 24",
    "36": "nada no Edital diz que a Etapa exige horário (a decisão de horário da `167`)",
    "66": "ação por intenção (OP-2)",
    "69": "repete a 67",
    "78": "ação por intenção (OP-2)",
    "81": "exportação para a matrícula fora nesta entrega (Q-MA-5)",
    "85": "encerrar o Edital fica fora (Q-MA-4)",
    "88": "ações por intenção (OP-2)",
    "89": "alerta técnico, e não atividade",
}

#: As linhas que a `196` ainda não cobre, e por quê — para a decisão do usuário.
PENDENTES = {
    "60": "acervo sem quadro: é da Supervisão, e a saída por Retificação fica no Centro (18/12)",
    "68": "todos os Julgadores impedidos: a leitura é da Supervisão, por recurso",
}
