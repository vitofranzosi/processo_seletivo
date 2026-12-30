"""O que existia na origem depois da publicação, e se refaz no destino (253, FR-15705, FR-15750).

A agenda de uma Etapa, a orientação de atendimento, o texto para depois da vaga confirmada, a
sequência de convocação transcrita e os documentos da formalização **não viajam**: têm data, lugar,
pessoa ou link, e são decisões sobre um certame que já está andando. O que viaja é só a notícia de
que existiam, pelo nome da Etapa ou do Perfil — que já estão no conteúdo.

Serve para uma coisa: a pessoa que importa não esquecer de refazê-las. Não cria tarefa, pendência
nem impedimento (FR-15752).

**Quem lê o que existia é a interface** (D-007), porque esses registros moram em apps que
dependem de `editais`. Este módulo só confere a forma e escreve as frases.
"""

LISTAS = ("agendas", "textos_depois_da_vaga", "sequencias_transcritas")
MARCAS = ("orientacoes_de_atendimento", "documentos_da_formalizacao")
MAXIMO_DE_NOMES = 100
TAMANHO_DO_NOME = 255

# O que sempre se faz no destino, exista ou não na origem: não vem no arquivo por ser de pessoas
# e da instalação.
SEMPRE = (
    "A Equipe do Processo e a alocação por Etapa, na página Equipe do Processo.",
    "A autoridade que assina, escolhida ao publicar.",
)


def vazio() -> dict:
    return {**{chave: [] for chave in LISTAS}, **dict.fromkeys(MARCAS, False)}


def normalizar(declarado) -> dict:
    """O que o arquivo — ou a interface — declara, só na forma conhecida.

    O arquivo é entrada não confiável: o que não é lista de nomes ou sim e não é descartado, e os
    nomes são cortados. Nada além disto chega à tela ou à trilha.
    """
    limpo = vazio()
    if not isinstance(declarado, dict):
        return limpo
    for chave in LISTAS:
        nomes = declarado.get(chave)
        if isinstance(nomes, list):
            vistos = []
            for nome in nomes[:MAXIMO_DE_NOMES]:
                texto = str(nome).strip()[:TAMANHO_DO_NOME] if isinstance(nome, str) else ""
                if texto and texto not in vistos:
                    vistos.append(texto)
            limpo[chave] = vistos
    for chave in MARCAS:
        limpo[chave] = declarado.get(chave) is True
    return limpo


def linhas(declarado) -> list:
    """As frases do que existia na origem, na ordem em que o certame as pede."""
    dito = normalizar(declarado)
    frases = [f"A agenda da Etapa «{nome}»." for nome in dito["agendas"]]
    frases += [
        f"A sequência de convocação do Perfil «{nome}», que na origem foi transcrita na ocupação "
        "porque o Edital não a publicou."
        for nome in dito["sequencias_transcritas"]
    ]
    if dito["orientacoes_de_atendimento"]:
        frases.append("As orientações para o atendimento da convocação.")
    frases += [
        f"O texto para depois da vaga confirmada, no Perfil «{nome}»."
        for nome in dito["textos_depois_da_vaga"]
    ]
    if dito["documentos_da_formalizacao"]:
        frases.append("A definição dos documentos encaminhados ao setor que formaliza.")
    return frases
