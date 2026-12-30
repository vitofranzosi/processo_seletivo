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
ETAPA = "a da lista reservada"


def _reservada(modalidade):
    return bool(modalidade) and (modalidade.get("name") or "").strip().casefold() != AMPLA


def nomes_reservados(conteudo):
    """`{nome publicado: o que se lê no lugar}`; vazio com a autorização dada."""
    if MOSTRA_O_NOME_DA_LISTA or not conteudo:
        return {}
    modalidades = {
        str(modalidade.get("id")): modalidade
        for perfil in conteudo.get("profiles") or []
        for modalidade in perfil.get("competitionModalities") or []
    }
    nomes = {m["name"]: LISTA for m in modalidades.values() if _reservada(m) and m.get("name")}
    for requisito in conteudo.get("documentRequirements") or []:
        if _reservada(modalidades.get(str(requisito.get("modalityId")))) and requisito.get("name"):
            nomes[requisito["name"]] = DOCUMENTO
    abertos = {str(m.get("code")) for m in modalidades.values() if not _reservada(m)}
    for etapa in conteudo.get("stages") or []:
        codigos = alcance.codigos(etapa)
        if codigos and not codigos & abertos and etapa.get("name"):
            nomes[etapa["name"]] = ETAPA
    return nomes


def sem_os_nomes(texto, nomes):
    """O texto com cada nome trocado, o mais longo primeiro, sem diferença de maiúscula."""
    for nome in sorted(nomes, key=len, reverse=True):
        no_lugar, padrao = nomes[nome], rf"(?<!\w){re.escape(nome)}(?!\w)"
        # "pela lista ‹nome›" e "a etapa ‹nome›" já trazem a palavra: sem isto, ela saía duas vezes.
        if no_lugar == LISTA:
            texto = re.sub(rf"\b(lista) {padrao}", r"\1 reservada", texto, flags=re.IGNORECASE)
        elif no_lugar == ETAPA:
            texto = re.sub(rf"\b(etapa) {padrao}", rf"\1 da {LISTA}", texto, flags=re.IGNORECASE)
        texto = re.sub(padrao, no_lugar, texto, flags=re.IGNORECASE)
    return texto


__all__ = ["LISTA", "MOSTRA_O_NOME_DA_LISTA", "nomes_reservados", "sem_os_nomes"]
