"""A regra de validade do processo seletivo — a forma que o Edital declara (187, FR-8900, T-002).

**Só o que os Editais da amostra escrevem.** Dois marcos — a publicação do resultado final (FIC) e a
da homologação do resultado final (bolsista) —, duração em meses ou anos, e três formas de
prorrogação: não prevista (173/2025), uma única vez por igual período (140/2025, 89/2026…) e por
igual período sem dizer quantas vezes (os FIC, 6.11). Data fixa, contagem a partir da publicação do
Edital e prorrogação por período diferente ficaram fora por decisão de 15/12/2026, por falta de
evidência.

**Os dois marcos são valores diferentes, e não um com dois nomes** (D-006 e o encaminhamento de
15/12): o GPS conta os dois do mesmo fato operacional, mas a cláusula publicada repete o que o
Edital nomeia. Fundi-los faria o Edital de bolsista dizer "resultado final" onde a norma diz
"homologação".

**`None` é "não estruturada"** — nunca "ilimitada" (FR-8904). A ausência é silêncio: o sistema não
recusa nada por validade e não afirma prazo nenhum.
"""

RESULTADO_FINAL = "FINAL_RESULT"
HOMOLOGACAO_DO_RESULTADO_FINAL = "FINAL_RESULT_HOMOLOGATION"
MARCOS = (RESULTADO_FINAL, HOMOLOGACAO_DO_RESULTADO_FINAL)

MESES = "MONTHS"
ANOS = "YEARS"
UNIDADES = (MESES, ANOS)
# Guarda contra erro de digitação, e não norma: nenhum Edital da amostra passa de dois anos.
TETO = {MESES: 120, ANOS: 10}

NAO_PREVISTA = "NONE"
UMA_UNICA_VEZ = "ONCE"
VEZES_NAO_DECLARADAS = "UNSPECIFIED_TIMES"
# A ordem é a de quanto cada forma concede, e é ela que a Retificação depois do início lê (T-009):
# "vezes não declaradas" concede mais do que "uma única vez" porque deixa a segunda prorrogação à
# definição institucional, em vez de proibi-la.
PRORROGACOES = (NAO_PREVISTA, UMA_UNICA_VEZ, VEZES_NAO_DECLARADAS)

ROTULO_DO_MARCO = {
    RESULTADO_FINAL: "Contada da publicação do resultado final",
    HOMOLOGACAO_DO_RESULTADO_FINAL: "Contada da publicação da homologação do resultado final",
}
ROTULO_DA_UNIDADE = {MESES: "meses", ANOS: "anos"}
ROTULO_DA_PRORROGACAO = {
    NAO_PREVISTA: "Não prevista no Edital",
    UMA_UNICA_VEZ: "Uma única vez, por igual período",
    VEZES_NAO_DECLARADAS: "Por igual período, sem número de vezes declarado",
}


# Os números como os Editais os escrevem — "2 (dois) anos" —, no masculino de "meses" e "anos". A
# tabela é própria, e não a do compositor: crescer aquela mudaria, em silêncio, a redação de todo
# prazo recursal de doze dias.
_EXTENSO = {
    1: "um",
    2: "dois",
    3: "três",
    4: "quatro",
    5: "cinco",
    6: "seis",
    7: "sete",
    8: "oito",
    9: "nove",
    10: "dez",
    11: "onze",
    12: "doze",
    15: "quinze",
    18: "dezoito",
    20: "vinte",
    24: "vinte e quatro",
    30: "trinta",
    36: "trinta e seis",
    48: "quarenta e oito",
}
_PUBLICACAO_DO_MARCO = {
    RESULTADO_FINAL: "da publicação do resultado final",
    HOMOLOGACAO_DO_RESULTADO_FINAL: "da publicação da homologação do resultado final",
}
_PRORROGACAO_DA_CLAUSULA = {
    NAO_PREVISTA: "",
    UMA_UNICA_VEZ: ", podendo ser prorrogado uma única vez, por igual período",
    VEZES_NAO_DECLARADAS: ", prorrogável por igual período",
}


def clausula(regra):
    """A cláusula de validade que a regra publica, ou `None` (187, FR-8906, T-003).

    **Uma função, quatro leitores**: o PDF nas duas apresentações, a prévia da composição — que é a
    norma acrescentada da seção — e o assistente de dúvidas. A prévia é a frase do documento por
    construção, e não uma segunda redação que pudesse divergir (SC-3100).

    **O marco é o que o Edital nomeia** — "resultado final" ou "homologação do resultado final" —,
    e "uma única vez" só sai na forma que o declara: o FIC diz "prorrogável por igual período", e o
    GPS não acrescenta limite que a norma não escreveu (D-007). A forma "não prevista" não escreve
    "improrrogável": o 173/2025 não o diz, e afirmar a negativa seria norma que ninguém publicou.
    """
    if not isinstance(regra, dict) or problemas(regra):
        return None
    duracao = regra["duration"]
    quantidade, unidade = duracao["amount"], duracao["unit"]
    if quantidade == 1:
        prazo = "1 (um) " + ("mês" if unidade == MESES else "ano")
    else:
        extenso = _EXTENSO.get(quantidade)
        numero = f"{quantidade} ({extenso})" if extenso else str(quantidade)
        prazo = f"{numero} " + ("meses" if unidade == MESES else "anos")
    return (
        f"O prazo de validade deste processo seletivo é de {prazo}, contado a partir da data "
        f"{_PUBLICACAO_DO_MARCO[regra['anchor']]}{_PRORROGACAO_DA_CLAUSULA[regra['extension']]}."
    )


def montar(*, marco, quantidade, unidade, prorrogacao):
    """O objeto publicado, a partir dos quatro valores da tela ou da importação."""
    return {
        "anchor": marco,
        "duration": {"amount": quantidade, "unit": unidade},
        "extension": prorrogacao,
    }


def problemas(regra):
    """`[(campo, frase)]` — vazio quando a regra é `None` ou bem formada.

    Lido pela gravação (recusa com o campo) e pela publicação (impeditivo), para o que chegar por
    outro canal que não a tela.
    """
    if regra is None:
        return []
    if not isinstance(regra, dict):
        return [("validity", "A validade declarada não tem a forma esperada.")]
    achados = []
    if regra.get("anchor") not in MARCOS:
        achados.append(("anchor", "Escolha de que publicação a validade é contada."))
    duracao = regra.get("duration") if isinstance(regra.get("duration"), dict) else {}
    unidade = duracao.get("unit")
    if unidade not in UNIDADES:
        achados.append(("unit", "Escolha se o prazo é em meses ou em anos."))
    quantidade = duracao.get("amount")
    if isinstance(quantidade, bool) or not isinstance(quantidade, int) or quantidade < 1:
        achados.append(("amount", "Informe o prazo de validade como número inteiro positivo."))
    elif unidade in TETO and quantidade > TETO[unidade]:
        achados.append(
            (
                "amount",
                f"O prazo de validade passa de {TETO[unidade]} {ROTULO_DA_UNIDADE[unidade]}. "
                "Confira o número.",
            )
        )
    if regra.get("extension") not in PRORROGACOES:
        achados.append(("extension", "Escolha se o Edital prevê prorrogação, e como."))
    return achados


def normalizada(regra):
    """A regra no formato canônico, ou `None`. Não inventa campo: o que faltar continua faltando."""
    if not isinstance(regra, dict):
        return None
    duracao = regra.get("duration") if isinstance(regra.get("duration"), dict) else {}
    return montar(
        marco=regra.get("anchor"),
        quantidade=duracao.get("amount"),
        unidade=duracao.get("unit"),
        prorrogacao=regra.get("extension"),
    )


def meses(regra):
    """A duração de um período em meses — o ano é doze meses, e nunca 365 dias (D-005)."""
    duracao = regra["duration"]
    return int(duracao["amount"]) * (12 if duracao["unit"] == ANOS else 1)


def concede(antes, depois):
    """A Retificação de `antes` para `depois` só concede? (T-009, D-009)

    Concede quando o marco e a unidade são os mesmos, a quantidade não diminui e a prorrogação não
    recua na ordem de `PRORROGACOES`. Unidade diferente não concede: comparar 24 meses com 2 anos
    exigiria conversão, e a Retificação que só troca a unidade não tem caso.
    """
    if not isinstance(antes, dict) or not isinstance(depois, dict):
        return False
    if antes.get("anchor") != depois.get("anchor"):
        return False
    da, dd = antes.get("duration") or {}, depois.get("duration") or {}
    if da.get("unit") != dd.get("unit"):
        return False
    if int(dd.get("amount") or 0) < int(da.get("amount") or 0):
        return False
    return PRORROGACOES.index(depois.get("extension")) >= PRORROGACOES.index(antes.get("extension"))
