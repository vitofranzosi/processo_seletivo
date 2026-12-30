"""O que do conteúdo do Edital não se mostra a quem atende, até a instituição autorizar (247).

O nome da lista reservada diz raça, deficiência ou origem escolar de uma pessoa identificada. O
portal o mostra a ela; se quem atende pode lê-lo é decisão da instituição, com o encarregado de
dados (FR-14923). **Até lá, não lê**: onde o nome apareceria, lê-se "lista reservada". O mesmo vale
para o documento e a etapa que só existem para quem está nela, porque o nome deles diz a mesma
coisa.

**A autorização é este ponto só**: `MOSTRA_O_NOME_DA_LISTA = True`.
"""

import re

from processo_seletivo.editais.domain import alcance

MOSTRA_O_NOME_DA_LISTA = False

AMPLA = "ampla concorrência"
LISTA = "lista reservada"
DOCUMENTO = "documento da lista reservada"
ETAPA = "Etapa reservada"


def _reservadas(conteudo):
    """`{id: modalidade}` das listas reservadas do Edital.

    A ampla é a que o Perfil aponta (`generalCompetitionModalityId`), e não a que tem o nome: "Ampla
    Concorrência (AC)" viraria lista reservada. O nome decide só onde nada foi apontado.
    """
    reservadas = {}
    for perfil in (conteudo or {}).get("profiles") or []:
        apontada = str(perfil.get("generalCompetitionModalityId") or "")
        for modalidade in perfil.get("competitionModalities") or []:
            nome = (modalidade.get("name") or "").strip()
            if str(modalidade.get("id")) != apontada and nome.casefold() != AMPLA:
                reservadas[str(modalidade.get("id"))] = modalidade
    return reservadas


def listas_reservadas(conteudo):
    """Os identificadores das listas cujo nome não se mostra; vazio com a autorização dada."""
    return set() if MOSTRA_O_NOME_DA_LISTA else set(_reservadas(conteudo))


def documento_reservado(requisito, conteudo):
    """O documento só é pedido a quem está numa lista reservada, pelo id dela ou pelo código."""
    if MOSTRA_O_NOME_DA_LISTA:
        return False
    reservadas = _reservadas(conteudo)
    codigos = {str(m.get("code")) for m in reservadas.values()}
    return (
        str(requisito.get("modalityId")) in reservadas
        or str(requisito.get("modalityCode") or "") in codigos
    )


def nomes_reservados(conteudo):
    """`{nome publicado: o que se lê no lugar}`; vazio com a autorização dada."""
    if MOSTRA_O_NOME_DA_LISTA or not conteudo:
        return {}
    reservadas = _reservadas(conteudo)
    codigos = {str(m.get("code")) for m in reservadas.values()}
    nomes = {m["name"]: LISTA for m in reservadas.values() if m.get("name")}
    requisitos = conteudo.get("documentRequirements") or []
    de_todos = {r.get("name") for r in requisitos if not documento_reservado(r, conteudo)}
    for requisito in requisitos:
        nome = requisito.get("name")
        # O mesmo nome pedido a todos não diz lista nenhuma, e trocá-lo esconderia o de quem não é.
        if nome and nome not in de_todos:
            nomes[nome] = DOCUMENTO
    for etapa in conteudo.get("stages") or []:
        alcancadas = alcance.codigos(etapa)
        if alcancadas and alcancadas <= codigos and etapa.get("name"):
            nomes[etapa["name"]] = ETAPA
    return nomes


def sem_os_nomes(texto, nomes):
    """O texto com cada nome trocado, o mais longo primeiro, sem diferença de maiúscula."""
    for nome in sorted(nomes, key=len, reverse=True):
        no_lugar, padrao = nomes[nome], rf"(?<!\w){re.escape(nome)}(?!\w)"
        # "pela lista ‹nome›", "pela reserva ‹nome›" e "a etapa ‹nome›" já trazem a palavra. Sem
        # isto ela saía duas vezes, e quem atende achava que faltava um pedaço da frase.
        if no_lugar == LISTA:
            texto = re.sub(rf"\b(lista) {padrao}", r"\1 reservada", texto, flags=re.IGNORECASE)
            texto = re.sub(rf"\b(reserva) {padrao}", r"\1", texto, flags=re.IGNORECASE)
        elif no_lugar == ETAPA:
            texto = re.sub(rf"\b(etapa) {padrao}", r"\1 reservada", texto, flags=re.IGNORECASE)
        texto = re.sub(padrao, no_lugar, texto, flags=re.IGNORECASE)
    return texto


__all__ = [
    "DOCUMENTO",
    "ETAPA",
    "LISTA",
    "MOSTRA_O_NOME_DA_LISTA",
    "documento_reservado",
    "listas_reservadas",
    "nomes_reservados",
    "sem_os_nomes",
]
