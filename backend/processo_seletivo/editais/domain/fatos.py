"""Os tipos de dado que o Edital pode exigir de quem se inscreve (015, D-2; 281).

`NASCIMENTO` é data, e com uma diferença só: o valor é o do cadastro do candidato, e ninguém o
digita de novo. É tipo próprio, e não marca ao lado da data, porque **muda de onde vem o valor**:
quem publica declara, o documento diz, e o Edital já publicado com `DATA` continua a perguntar (281,
D-001).
"""

DATA, INTEIRO, NASCIMENTO = "DATA", "INTEIRO", "NASCIMENTO"
TIPOS = (DATA, INTEIRO, NASCIMENTO)
#: Os que guardam data: é o que o desempate compara.
DATAS = frozenset({DATA, NASCIMENTO})
NOMES = {DATA: "data", INTEIRO: "número inteiro", NASCIMENTO: "data de nascimento do cadastro"}


def parece_nascimento(fato) -> bool:
    """Uma data pedida à mão cujo nome é o da que o cadastro já tem. Só para avisar quem elabora."""
    return fato.get("type") == DATA and "nascimento" in (fato.get("label") or "").casefold()


def usados_no_desempate(perfil) -> set:
    """As identidades dos dados que algum critério de desempate do Perfil lê."""
    return {
        str((criterio.get("parameters") or {}).get("factId"))
        for marco in perfil.get("classificationMilestones") or []
        for criterio in marco.get("tiebreakers") or []
        if (criterio.get("parameters") or {}).get("factId")
    }
