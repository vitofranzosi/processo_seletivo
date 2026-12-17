"""O texto do comunicado: blocos, endereços e o que impede publicá-lo (192, T-007 a T-009).

**Uma função de domínio para o PDF e para a página** (T-007). O documento e a página pública
leem os mesmos blocos, já partidos no conteúdo público do ato: a página não repete a análise, e o
que se lê é o que o resumo identifica. Os endereços usam os **mesmos padrões** do compositor,
importados e não copiados, para que PDF e página reconheçam o mesmo endereço.

**Texto simples, e nada mais** (FR-9419): linha em branco separa parágrafos; linha que começa com
"•" ou "-" seguido de espaço é item; qualquer marcação escrita sai como texto. Não há HTML aqui nem
em lugar nenhum do caminho — a página escreve os blocos com autoescape.
"""

import re
from dataclasses import dataclass

from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.comunicados.models import (
    LIMITE_DO_MOTIVO,
    LIMITE_DO_TEXTO,
    LIMITE_DO_TITULO,
)
from processo_seletivo.inscricoes.domain.pessoais import cpf_valido, mascarar_cpf
from processo_seletivo.publicacoes.domain import grafia
from processo_seletivo.publicacoes.infrastructure.pdf import ENDERECO_DA_WEB, ENDERECO_DE_EMAIL

MINIMO_DO_TITULO = 3
MINIMO_DO_MOTIVO = 10

_ITEM = re.compile(r"^[•\-]\s+(.*)$")
_LINHA_EM_BRANCO = re.compile(r"\n[ \t]*\n")

# O CPF em forma de CPF, com ou sem a pontuação dele (T-009). As fronteiras recusam o pedaço de
# sequência maior — de CNPJ, de número de processo, de telefone sem pontuação colado a outro número
# —, e o que casa ainda passa pelos dígitos verificadores, que é o que separa um CPF possível de
# onze dígitos quaisquer.
_CPF = re.compile(r"(?<![\d.\-/])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\d/]|[.\-]\d)")


@dataclass(frozen=True)
class Paragrafo:
    texto: str


@dataclass(frozen=True)
class Item:
    texto: str


@dataclass(frozen=True)
class Problema:
    """O que impede publicar: o campo, a linha, o código estável e a frase (UX-1210)."""

    campo: str
    codigo: str
    mensagem: str
    linha: int | None = None


ROTULOS = {"titulo": "Título", "texto": "Texto", "motivo": "Motivo"}


def normalizar(texto):
    """O texto como o documento o imprime: a grafia normalizada, as quebras num formato só.

    A normalização da grafia vem antes de partir: o marcador `●` colado do Word vira `•` e passa a
    ser item, e o separador de linha do Pages vira quebra — a página e o PDF leem a mesma estrutura.
    """
    texto = str(texto or "").replace("\r\n", "\n").replace("\r", "\n")
    return grafia.normalizar(texto).strip()


def blocos(texto):
    """Os parágrafos e os itens, na ordem em que foram escritos (FR-9419, FR-9423).

    Dentro de um parágrafo, a quebra de linha simples é só quebra: as linhas se juntam. A linha
    seguinte a um item, sem marcador e sem linha em branco no meio, continua o item.
    """
    resultado = []
    for trecho in _LINHA_EM_BRANCO.split(normalizar(texto)):
        atual = None
        for linha in trecho.split("\n"):
            linha = linha.strip()
            if not linha:
                continue
            casado = _ITEM.match(linha)
            if casado and casado.group(1).strip():
                if atual is not None:
                    resultado.append(atual)
                atual = Item(casado.group(1).strip())
            elif atual is None:
                atual = Paragrafo(linha)
            else:
                atual = type(atual)(f"{atual.texto} {linha}")
        if atual is not None:
            resultado.append(atual)
    return tuple(resultado)


def blocos_em_dicionario(texto):
    """Os blocos como o conteúdo público os grava: `{"paragrafo": …}` ou `{"item": …}`."""
    return [
        {"item" if isinstance(bloco, Item) else "paragrafo": bloco.texto} for bloco in blocos(texto)
    ]


def segmentos(texto):
    """O texto partido em pedaços de texto e de endereço, para a página (FR-9421).

    Cada pedaço é `(texto, href)`, com `href` vazio no texto comum. Só `http`, `https` e `mailto`:
    os padrões não reconhecem outro esquema, e `javascript:` sai como texto. O e-mail precedido de
    "/" ou ":" é parte de um endereço da web, e não vira link próprio — a mesma regra do PDF.
    """
    texto = str(texto or "")
    achados = []
    for casado in ENDERECO_DA_WEB.finditer(texto):
        achados.append((casado.start(), casado.end(), casado.group(0)))
    for casado in ENDERECO_DE_EMAIL.finditer(texto):
        if texto[: casado.start()].endswith(("/", ":")):
            continue
        if any(inicio < casado.end() and casado.start() < fim for inicio, fim, _ in achados):
            continue
        achados.append((casado.start(), casado.end(), "mailto:" + casado.group(0)))
    achados.sort()
    pedacos, posicao = [], 0
    for inicio, fim, href in achados:
        if inicio > posicao:
            pedacos.append((texto[posicao:inicio], ""))
        pedacos.append((texto[inicio:fim], href))
        posicao = fim
    if posicao < len(texto):
        pedacos.append((texto[posicao:], ""))
    return pedacos


def enderecos(texto):
    """Os endereços da web e de e-mail do texto, na ordem, sem repetir."""
    vistos = []
    for pedaco, href in segmentos(texto):
        if href and pedaco not in vistos:
            vistos.append(pedaco)
    return vistos


def _linha(texto, posicao):
    return texto.count("\n", 0, posicao) + 1


def cpfs(texto):
    """`[(linha, mascarado)]` de cada CPF **válido** do texto (FR-9461, D-005).

    O número nunca sai inteiro (FR-9462): o aviso o mostra mascarado, e a trilha não o vê.
    """
    texto = normalizar(texto)
    return [
        (_linha(texto, casado.start()), mascarar_cpf(casado.group(0)))
        for casado in _CPF.finditer(texto)
        if cpf_valido(casado.group(0))
    ]


def _sem_grafia(campo, texto):
    problemas = []
    for numero, linha in enumerate(normalizar(texto).split("\n"), 1):
        for caractere in grafia.sem_grafia(linha):
            problemas.append(
                Problema(
                    campo,
                    nomes.CARACTERE_SEM_GRAFIA,
                    f"{ROTULOS[campo]}, linha {numero}: o caractere {grafia.descrever(caractere)} "
                    "não pode sair no documento. Troque-o por palavras ou por um caractere comum "
                    "(por exemplo, «maior ou igual a» no lugar de «≥»).",
                    numero,
                )
            )
    return problemas


def _com_cpf(campo, texto):
    return [
        Problema(
            campo,
            nomes.COM_CPF,
            f"{ROTULOS[campo]}, linha {linha}: parece haver um CPF ({mascarado}). Retire-o ou, se "
            "for outro número, escreva-o com a pontuação habitual dele.",
            linha,
        )
        for linha, mascarado in cpfs(texto)
    ]


def problemas(titulo, texto, motivo=None):
    """Tudo o que impede publicar, com o campo e a linha (FR-9418, FR-9454, FR-9462, UX-1210).

    Ao guardar e na prévia, são avisos; na publicação, a primeira é a recusa. `motivo` é `None`
    quando não há sem efeito — o comunicado comum não tem motivo para conferir.
    """
    achados = []
    titulo_limpo = str(titulo or "").strip()
    if "\n" in titulo_limpo or "\r" in titulo_limpo:
        achados.append(
            Problema("titulo", nomes.TITULO_INVALIDO, "Título: escreva o título numa linha só.")
        )
    if not MINIMO_DO_TITULO <= len(titulo_limpo) <= LIMITE_DO_TITULO:
        achados.append(
            Problema(
                "titulo",
                nomes.TITULO_INVALIDO,
                f"Título: escreva de {MINIMO_DO_TITULO} a {LIMITE_DO_TITULO} caracteres "
                f"(agora são {len(titulo_limpo)}).",
            )
        )
    texto_limpo = normalizar(texto)
    if not texto_limpo:
        achados.append(Problema("texto", nomes.TEXTO_INVALIDO, "Texto: escreva o comunicado."))
    elif len(texto_limpo) > LIMITE_DO_TEXTO:
        achados.append(
            Problema(
                "texto",
                nomes.TEXTO_INVALIDO,
                f"Texto: o limite é de {LIMITE_DO_TEXTO} caracteres (agora são "
                f"{len(texto_limpo)}).",
            )
        )
    if motivo is not None:
        motivo_limpo = str(motivo or "").strip()
        if not MINIMO_DO_MOTIVO <= len(motivo_limpo) <= LIMITE_DO_MOTIVO:
            achados.append(
                Problema(
                    "motivo",
                    nomes.MOTIVO_INVALIDO,
                    f"Motivo: escreva de {MINIMO_DO_MOTIVO} a {LIMITE_DO_MOTIVO} caracteres "
                    f"(agora são {len(motivo_limpo)}).",
                )
            )
    campos = [("titulo", titulo), ("texto", texto)]
    if motivo is not None:
        campos.append(("motivo", motivo))
    for campo, valor in campos:
        achados.extend(_sem_grafia(campo, valor))
    for campo, valor in campos:
        achados.extend(_com_cpf(campo, valor))
    return achados
