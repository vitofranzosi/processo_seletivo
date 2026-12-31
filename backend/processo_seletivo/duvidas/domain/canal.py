"""O canal de atendimento: o do Edital primeiro, o da unidade só na falta (070, `R-011`).

**O contato declarado vem antes do texto** (238, FR-14045). O Edital que o declara já respondeu à
pergunta, e o que estiver escrito numa seção só entra quando diz outra coisa — aí são dois canais
publicados, e a regra abaixo continua valendo.

**O sistema acha o canal, e não o escolhe** (`D-005`). O Edital escreve o canal em texto livre, às
vezes em mais de um lugar. Achar é seleção — o parágrafo que fala de dúvida e traz um contato.
Escolher entre dois canais declarados seria interpretar o ato, e o erro mandaria a dúvida para o
lugar errado. Por isso dois canais distintos viram "Fontes divergentes" e ponto para revisão
(`FR-1440`).

**As listas são fechadas e pequenas.** Falso positivo vira ponto para revisão a mais; falso negativo
põe o canal institucional no lugar do do Edital. Os dois aparecem na validação interna, que existe
para isso. "Informações", sozinho, ficou de fora: alcançaria "Informações Gerais sobre o Curso".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from processo_seletivo.duvidas.domain import leitura
from processo_seletivo.duvidas.domain.estruturas import CANAL_DO_EDITAL, CANAL_INSTITUCIONAL, Canal
from processo_seletivo.editais.domain import contato as regra_do_contato
from processo_seletivo.shared.texto import dobrar

#: Raízes, comparadas depois de `dobrar()` (sem acento, sem caixa).
TERMOS_DE_DUVIDA = ("duvida", "esclarec", "atendimento", "contato", "informacoes sobre este edital")
#: Palavras que restringem as dúvidas ao canal (`FR-1442`).
TERMOS_DE_EXCLUSIVIDADE = ("exclusivamente", "somente", "unicamente", "apenas")

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
ENDERECO = re.compile(r"(?:https?://|www\.)[^\s,;)]+", re.IGNORECASE)
TELEFONE = re.compile(r"(?<!\d)(?:\(?\d{2}\)?\s?)?\d{4,5}-?\d{4}(?!\d)")


def _normalizar_endereco(valor):
    return valor.rstrip("./").lower()


def contatos(paragrafo: str) -> tuple[str, ...]:
    """Os contatos do parágrafo, normalizados — e-mail, endereço eletrônico, telefone."""
    achados = []
    for email in EMAIL.findall(paragrafo):
        achados.append(email.rstrip(".").lower())
    sem_email = EMAIL.sub(" ", paragrafo)
    for endereco in ENDERECO.findall(sem_email):
        achados.append(_normalizar_endereco(endereco))
    sem_endereco = ENDERECO.sub(" ", sem_email)
    for telefone in TELEFONE.findall(sem_endereco):
        achados.append(re.sub(r"\D", "", telefone))
    vistos = []
    for item in achados:
        if item not in vistos:
            vistos.append(item)
    return tuple(vistos)


def _de_duvida(paragrafo: str) -> bool:
    dobrado = dobrar(paragrafo)
    return any(termo in dobrado for termo in TERMOS_DE_DUVIDA)


def exclusivo(paragrafo: str) -> bool:
    palavras = set(re.findall(r"\w+", dobrar(paragrafo)))
    return any(termo in palavras for termo in TERMOS_DE_EXCLUSIVIDADE)


@dataclass(frozen=True)
class EscritoNoTexto:
    """Um parágrafo de seção que fala de dúvida e traz um contato."""

    secao: dict
    posicao: int
    paragrafo: str
    contatos: tuple[str, ...]


def escritos_no_texto(conteudo):
    """Os canais que o texto livre informa, um por parágrafo."""
    escritos = []
    for secao in conteudo.get("sections") or []:
        if not isinstance(secao, dict):
            continue
        texto = leitura.texto_da_secao(secao)
        if not isinstance(texto, str):
            continue
        for posicao, paragrafo in leitura.paragrafos(texto):
            achados = contatos(paragrafo)
            if achados and _de_duvida(paragrafo):
                escritos.append(EscritoNoTexto(secao, posicao, paragrafo, achados))
    return escritos


def diferentes_do_declarado(achados, declarado):
    """Os contatos do texto que não são o declarado; o telefone pode vir escrito sem o DDD."""
    email = declarado.email.lower()
    telefone = re.sub(r"\D", "", declarado.telefone)
    return tuple(
        achado
        for achado in achados
        if achado != email and not (telefone and achado.isdigit() and telefone.endswith(achado))
    )


def canal(conteudo, canal_institucional: str = "") -> Canal:
    """O canal desta versão do Edital, com os parágrafos literais de onde ele saiu."""
    encontrados = []
    paragrafos = []
    exclusividade = False
    declarado = regra_do_contato.do_conteudo(conteudo)
    if declarado.declarado:
        # O telefone vai no cartão, com a cláusula, e não na lista: e-mail e telefone declarados
        # juntos são um canal só, e contá-los os faria "divergentes".
        encontrados.append(declarado.email.lower())
        clausula = regra_do_contato.clausula(declarado)
        paragrafos.append(
            leitura.texto(
                leitura.onde_secao({"title": "Informações gerais"}),
                f"/{regra_do_contato.EMAIL}",
                clausula,
            )
        )
        exclusividade = exclusivo(clausula)
    for escrito in escritos_no_texto(conteudo):
        achados = escrito.contatos
        if declarado.declarado:
            achados = diferentes_do_declarado(achados, declarado)
            if not achados:
                continue
        paragrafos.append(
            leitura.texto(
                leitura.onde_secao(escrito.secao),
                leitura.caminho_da_secao(escrito.secao),
                escrito.paragrafo,
                posicao=escrito.posicao,
            )
        )
        exclusividade = exclusividade or exclusivo(escrito.paragrafo)
        for achado in achados:
            if achado not in encontrados:
                encontrados.append(achado)
    if encontrados:
        return Canal(CANAL_DO_EDITAL, tuple(encontrados), tuple(paragrafos), exclusividade)
    institucional = (canal_institucional or "").strip()
    return Canal(CANAL_INSTITUCIONAL, (institucional,) if institucional else ())


def em_palavras(canal_encontrado: Canal) -> str:
    """O canal para a explicação que encaminha (`FR-1423`)."""
    if not canal_encontrado.contatos:
        # Sem canal nenhum, não há a quem encaminhar: "procure o atendimento institucional"
        # mandava a um canal que a própria P-11 diz não existir (`FR-1441`, validação de 12/10).
        return ""
    if canal_encontrado.divergente:
        return "um dos canais que o Edital informa, mostrados abaixo"
    if canal_encontrado.origem == CANAL_INSTITUCIONAL:
        return f"o canal institucional ({canal_encontrado.contatos[0]})"
    return f"o canal que o Edital informa ({canal_encontrado.contatos[0]})"
