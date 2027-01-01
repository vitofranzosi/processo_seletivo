"""A conferência leve: o que dá para saber de um PDF sem biblioteca nenhuma.

Ela não lê o documento. Procura as peças sem as quais nenhum leitor começa:

  recusar  não há página, ou não há índice nem nada de onde refazê-lo — em geral, arquivo cortado
  avisar   o índice não está onde o final do arquivo diz, ou o arquivo declara proteção por senha
  ok       o resto

Só `bytes` e expressão regular de custo linear: nada é descomprimido, e nenhuma referência é seguida.
"""

import re

CABECALHO_ATE = 1024  # onde os leitores ainda procuram o "%PDF-"
FINAL = re.compile(rb"startxref[\s\0]{1,8}(\d{1,12})")
ALVO = re.compile(rb"[\s\0]{0,8}(?:xref|\d{1,10}[\s\0]{1,4}\d{1,5}[\s\0]{1,4}obj)")
# De onde um leitor refaz o índice perdido: um trailer com a raiz, ou um índice comprimido.
INDICE_COMPRIMIDO = re.compile(rb"/Type[\s\0]{0,4}/XRef\b")
TRAILERS, TRAILER_ATE = 50, 4096
PAGINA = re.compile(rb"/Type[\s\0]{0,4}/(?:Page\b|ObjStm\b)")
SENHA = re.compile(rb"/Encrypt[\s\0]{0,4}(?:\d{1,10}[\s\0]{1,4}\d{1,5}[\s\0]{1,4}R\b|<<)")


def _da_para_refazer(b: bytes) -> bool:
    """Há um trailer com a raiz, ou um índice comprimido? Com teto, para não custar o quadrado."""
    if INDICE_COMPRIMIDO.search(b):
        return True
    onde = len(b)
    for _ in range(TRAILERS):
        onde = b.rfind(b"trailer", 0, onde)
        if onde < 0:
            return False
        if b.find(b"/Root", onde, onde + TRAILER_ATE) >= 0:
            return True
    return False


def conferir(b: bytes) -> tuple[str, str]:
    inicio = b.find(b"%PDF-", 0, CABECALHO_ATE + 5)
    if inicio < 0:
        return "recusar", "não é PDF"
    if not PAGINA.search(b):
        return "recusar", "sem nenhuma página"
    fim = b.rfind(b"startxref")
    final = FINAL.match(b, fim) if fim >= 0 else None
    alvo = int(final[1]) if final else -1
    no_lugar = final and any(ALVO.match(b, alvo + d) for d in {0, inicio})
    if not no_lugar:
        if not _da_para_refazer(b):
            return "recusar", "incompleto"
        return "avisar", "final estranho"
    if SENHA.search(b):
        return "avisar", "protegido"
    return "ok", ""
