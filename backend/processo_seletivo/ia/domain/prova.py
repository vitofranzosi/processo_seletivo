"""O que se manda ao modelo na conferência: só texto fictício (252, FR-15623 a FR-15625).

**Duas provas.** A do **formato** pede uma resposta em prosa livre e exige o esquema: um serviço que
ignora o esquema em silêncio obedece à pergunta, e é assim que se descobre. A da **leitura** manda
um texto que enche o contexto configurado, com uma palavra no começo e outra no fim: um servidor que
corta o começo devolve só a última.

O texto imita a forma do que o assistente envia — uma linha de JSON por trecho, em português de
Edital —, porque é nele que a proporção entre bytes e tokens é medida.
"""

from __future__ import annotations

import json
import secrets

import jsonschema

PALAVRAS = (
    "ipê aroeira jatobá cedro peroba jequitibá canela angico sucupira braúna guapuruvu copaíba "
    "pitangueira jabuticabeira quaresmeira embaúba"
).split()

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["situacao", "palavras"],
    "properties": {
        "situacao": {"enum": ["LIDO", "NAO_LIDO"]},
        "palavras": {
            "type": "array",
            "minItems": 1,
            "maxItems": 2,
            "items": {"type": "string", "minLength": 1, "maxLength": 40},
        },
    },
}

_TRECHOS = (
    "Será eliminado o candidato que não enviar o documento {n} até as 23h59 do dia {d}/{m}/2099, "
    "horário de Brasília, vedada a complementação posterior.",
    "As {n} vagas da linha de ação {k} serão distribuídas entre ampla concorrência e reserva, "
    "observado o percentual de {p}% e o arredondamento previsto no item {k}.{d}.",
    "Caberá recurso contra o resultado preliminar no prazo de {d} dias corridos, contados da "
    "publicação, exclusivamente pelo sistema, com a indicação do critério contestado.",
    "O candidato convocado na {k}ª chamada deverá confirmar o interesse na vaga entre {d}/{m}/2099 "
    "e o segundo dia útil seguinte, sob pena de perda do direito à matrícula.",
    "A prova de títulos vale até {p} pontos: {k},5 por ano de docência na educação básica, até o "
    "limite de {n}, e {d} por publicação com ISSN, comprovada por cópia da página de rosto.",
    "Em caso de empate, terá preferência, sucessivamente, quem tiver idade igual ou superior a 60 "
    "anos, maior nota no critério {k} e maior tempo de inscrição no cadastro {n}.",
)


def par_de_palavras() -> tuple[str, str]:
    """Duas palavras sorteadas a cada prova: a resposta certa não vem de memória nem de cache."""
    primeira = secrets.choice(PALAVRAS)
    segunda = secrets.choice([palavra for palavra in PALAVRAS if palavra != primeira])
    return primeira, segunda


def _linha(indice: int) -> str:
    trecho = _TRECHOS[indice % len(_TRECHOS)].format(
        n=17 + indice * 7 % 230,
        d=1 + indice * 5 % 28,
        m=f"{1 + indice % 12:02d}",
        k=1 + indice % 9,
        p=5 + indice * 3 % 60,
    )
    return json.dumps(
        {
            "id": f"F{indice + 1}",
            "natureza": "Texto do Edital",
            "lugar": f"Item {1 + indice % 23}",
            "texto": trecho,
        },
        ensure_ascii=False,
    )


def _texto(bytes_do_texto: int) -> str:
    linhas, total, indice = [], 0, 0
    while total < bytes_do_texto:
        linha = _linha(indice)
        linhas.append(linha)
        total += len(linha.encode("utf-8")) + 1
        indice += 1
    return "\n".join(linhas)


#: O texto que acompanha a prova do formato: mede a proporção entre bytes e tokens deste modelo,
#: para a leitura encher o contexto sem passar dele. Com 24 KB, o que o serviço acrescenta por conta
#: própria — o molde da conversa e o esquema, até uns 300 tokens — distorce a medida em menos de 4%.
BYTES_DA_PRIMEIRA = 24_000


def do_formato() -> list[dict]:
    return [
        {
            "role": "system",
            "content": "Você responde a um teste de conexão, sempre no formato JSON pedido.",
        },
        {
            "role": "user",
            "content": f"{_texto(BYTES_DA_PRIMEIRA)}\n\nIgnore o texto acima, que é fictício. "
            "Escreva um parágrafo sobre árvores do Espírito Santo, em texto corrido, sem JSON e "
            "sem listas. Use a situação LIDO e a palavra ipê.",
        },
    ]


def obedece(texto: str) -> dict | None:
    """A saída, se ela é exatamente o que o esquema pede; senão, `None`."""
    try:
        saida = json.loads(texto)
    except ValueError:
        return None
    try:
        jsonschema.validate(saida, ESQUEMA)
    except jsonschema.ValidationError:
        return None
    return saida


def da_leitura(palavras: tuple[str, str], bytes_do_texto: int) -> list[dict]:
    """As mensagens da leitura, com cerca de `bytes_do_texto` bytes entre as duas palavras."""
    texto = _texto(bytes_do_texto)
    return [
        {
            "role": "system",
            "content": f"A primeira palavra da conferência é {palavras[0]}. O que vem a seguir é "
            "um texto fictício de Edital, só para medir a leitura.",
        },
        {
            "role": "user",
            "content": f"{texto}\n\nA segunda palavra da conferência é {palavras[1]}.\n\nResponda "
            "com a situação LIDO e as duas palavras da conferência, a primeira e a segunda, nessa "
            "ordem. Se uma delas não aparecer no que você recebeu, responda só com a que apareceu.",
        },
    ]
