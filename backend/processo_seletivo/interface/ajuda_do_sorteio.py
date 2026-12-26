"""A ajuda de cada campo do sorteio, escrita uma vez (207, FR-11133, FR-11145).

**Em duas partes.** `(a frase, o resto)`: a frase é o que se precisa para preencher, e fica à vista
abaixo do campo no sorteio do Edital; o resto é forma, razão e consequência, para quem abre o "Como
preencher estes campos" ou o detalhe ao lado. A primeira versão punha tudo à vista, e os dois campos
principais tinham mais de cem palavras em volta: o aviso que importava — o dia é o da fonte, e não o
da comissão — se perdia no meio.

**A frase é a mesma em todo lugar** (035, FR-509; 124, FR-3967): aqui ela se escreve uma vez, e o
cartão do marco, a etapa e a ajuda leem daqui.

**Sem número de concurso** (FR-11120): o exemplo "6115" era um concurso já realizado, e quem o
copiava gravava um sorteio que a submissão recusa.
"""

EM_BRANCO = "Em branco, o GPS escreve a frase da regra escolhida."

AJUDAS = {
    "occurrenceAt": (
        # O dia do fim de semana mudou de sábado para domingo em 19/07/2026, e ainda varia (227).
        "O dia em que a fonte extrai os números, e não o do sorteio pela comissão. A Loteria "
        "Federal extrai, em geral, às quartas e no fim de semana, no sábado ou no domingo.",
        "Vale o horário de Brasília. Antes desse instante, não haver resultado quer dizer que a "
        "fonte ainda não publicou, e não que não publicará.",
    ),
    "occurrence": (
        "Só o número: sem ano, dígito verificador nem nome da fonte.",
        "A numeração é seguida: conte as extrações desde o último concurso realizado, que "
        "“Conferir na Caixa” informa com o campo em branco, até o dia escolhido. É do número "
        "final que sai a extração seguinte, quando a fonte não publica a declarada; sem ele, não "
        "há substituta e prosseguir exige Retificação.",
    ),
    "derivation": (
        "Por que vale este concurso, e não outro.",
        "Por exemplo, a primeira extração depois do fim das inscrições. No Edital, sai em “Qual "
        "concurso”.",
    ),
    "algorithm": (
        "O cálculo público que transforma os números na ordem.",
        "Com os dados do Edital, qualquer pessoa pode refazê-lo e conferir o resultado.",
    ),
    "source": (
        "De onde vêm os números.",
        "É essa a fonte que o GPS consulta depois da extração.",
    ),
    "normalization/rule": (
        "Como o resultado publicado vira a semente, que é o número usado no cálculo da ordem.",
        "",
    ),
    "normalization/text": (EM_BRANCO, "É a frase que o Edital publica sobre a semente."),
    "substitutionRule/rule": (
        "O que vale se a fonte não publicar a extração declarada.",
        # A Caixa não diz que uma extração deixou de acontecer (227): a troca não sai sozinha.
        "Com a Loteria Federal, o GPS não troca de concurso sozinho: se a extração não acontecer, "
        "retifique o Edital declarando outra, ainda por acontecer.",
    ),
    "substitutionRule/text": (
        EM_BRANCO,
        "É a frase que o Edital publica sobre a falta da extração.",
    ),
    "qualifyingStageId": (
        "Deixe em nenhuma quando o sorteio vier antes da análise documental: entram todas as "
        "inscrições enviadas.",
        "Só vale Etapa marcada neste marco.",
    ),
}


def completa(campo):
    return " ".join(parte for parte in AJUDAS[campo] if parte)
