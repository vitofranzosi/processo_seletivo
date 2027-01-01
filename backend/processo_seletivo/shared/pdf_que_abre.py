"""O PDF abre? O que dá para saber sem biblioteca nova e sem ler o documento (285).

O GPS conferia só o começo do arquivo, e aceitava o PDF cortado ao meio e o que pede senha: a
comissão descobria depois do prazo. Aqui se procuram as peças sem as quais nenhum leitor começa.

- **INCOMPLETO**: não há página nem lista de páginas, ou não há índice nem de onde refazê-lo.
- **PEDE_SENHA**: protegido, tudo o que a conta pede foi lido, e a senha vazia não abre. O que só
  proíbe imprimir ou copiar abre.
- **DUVIDA**: todo o resto que não se pôde confirmar. **Recusar um documento bom no último dia custa
  a vaga de alguém**: o que o GPS não soube ler é dúvida, e não recusa.
- **ABRE**: nada disso. Não quer dizer legível, certo nem autêntico, e a tela não pode dizer isso.

**Nada é descomprimido**, e por isso o arquivo feito para travar não tem o que explorar. As
expressões têm custo linear, e o que se lê em laço tem teto. De onde saiu e o que não pega:
`doc/estudo-integridade-dos-pdfs-2027-01-01.md`.
"""

import re
from hashlib import md5, sha256, sha384, sha512

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ABRE, DUVIDA, INCOMPLETO, PEDE_SENHA = "ABRE", "DUVIDA", "INCOMPLETO", "PEDE_SENHA"

# O formato aceita qualquer espaço entre dois termos; o teto é só para o custo não crescer.
_ESPACO = rb"[\s\0]{0,64}"
_ESPACOS = rb"[\s\0]{1,64}"
_FINAL = re.compile(rb"startxref" + _ESPACOS + rb"(\d{1,12})")
_TABELA = re.compile(_ESPACO + rb"xref")
_OBJETO = re.compile(_ESPACO + rb"\d{1,10}" + _ESPACOS + rb"\d{1,5}" + _ESPACOS + rb"obj")
_INDICE_COMPRIMIDO = re.compile(rb"/Type" + _ESPACO + rb"/XRef\b")
_PAGINA = re.compile(rb"/Type" + _ESPACO + rb"/(?:Page\b|ObjStm\b)")
_DICIONARIO_ATE = 8192


def conferir(conteudo: bytes) -> str:
    """A situação de um arquivo que já se sabe começar por `%PDF-`."""
    tem_pagina = _PAGINA.search(conteudo)
    final = _dicionario_do_final(conteudo)
    if final is None:
        da_para_refazer = b"trailer" in conteudo or _INDICE_COMPRIMIDO.search(conteudo)
        return DUVIDA if tem_pagina and da_para_refazer else INCOMPLETO
    if not tem_pagina:
        # O nome pode estar escrito de um jeito que aqui não se reconhece, e o leitor, sim.
        return DUVIDA if b"/Kids" in conteudo else INCOMPLETO
    if b"/Encrypt" not in final:
        return ABRE
    abre = _abre_sem_senha(conteudo, final)
    return DUVIDA if abre is None else ABRE if abre else PEDE_SENHA


def _dicionario_do_final(conteudo) -> bytes | None:
    """O dicionário do índice para onde o final do arquivo aponta, ou `None` se ele não está lá.

    **Só nele se procura a proteção.** No arquivo inteiro, um PDF protegido anexado dentro de outro
    passaria por ser a proteção do de fora.
    """
    onde = conteudo.rfind(b"startxref")
    final = _FINAL.match(conteudo, onde) if onde >= 0 else None
    if not final:
        return None
    alvo = int(final[1])
    if _TABELA.match(conteudo, alvo):
        alvo = conteudo.find(b"trailer", alvo)
        if alvo < 0:
            return None
        return conteudo[alvo : alvo + _DICIONARIO_ATE].split(b"startxref")[0]
    if _OBJETO.match(conteudo, alvo):
        return conteudo[alvo : alvo + _DICIONARIO_ATE].split(b"stream")[0]
    return None


# --- A senha vazia abre? ------------------------------------------------------------------------
# As contas são as do formato (ISO 32000-2, 7.6.4): RC4 e MD5 nas revisões antigas, e SHA-2 com AES
# na 6. Não protegem nada aqui: só respondem o que qualquer leitor responde ao abrir.

_ENCHIMENTO = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")
_REFERENCIA = re.compile(
    rb"/Encrypt" + _ESPACO + rb"(\d{1,10})" + _ESPACOS + rb"(\d{1,5})" + _ESPACOS + rb"R\b"
)
_ESCAPES = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}
_CANDIDATOS = 20


def _abre_sem_senha(conteudo, final) -> bool | None:
    """`None` quando não deu para saber: quem chama avisa, e não recusa."""
    referencia = _REFERENCIA.search(final)
    if not referencia:
        return None
    cabeca = re.compile(
        rb"(?<!\d)%s" % referencia[1] + _ESPACOS + referencia[2] + _ESPACOS + rb"obj"
    )
    respostas = set()
    # O mesmo número pode aparecer de novo, numa atualização ou num PDF anexado: basta um que abra.
    for achado in list(cabeca.finditer(conteudo))[-_CANDIDATOS:]:
        trecho = conteudo[achado.end() : achado.end() + _DICIONARIO_ATE].split(b"endobj")[0]
        try:
            respostas.add(_a_senha_vazia_serve(trecho, final))
        except (ArithmeticError, AttributeError, LookupError, TypeError, ValueError):
            respostas.add(None)
    if True in respostas:
        return True
    return False if respostas == {False} else None


def _a_senha_vazia_serve(protecao, final) -> bool | None:
    versao, revisao = _inteiro(protecao, b"V"), _inteiro(protecao, b"R")
    if b"/Standard" not in protecao or (versao, revisao) not in _TAMANHO_DA_CHAVE:
        return None  # Por certificado, ou uma combinação que não se sabe conferir.
    dono, usuario = _cadeia(protecao, b"O"), _cadeia(protecao, b"U")
    if len(dono) < 32 or len(usuario) < (48 if versao == 5 else 32):
        return None
    if revisao == 5:
        return sha256(usuario[32:40]).digest() == usuario[:32]
    if revisao == 6:
        return _resumo_da_revisao_6(usuario[32:40]) == usuario[:32]
    quantos = _TAMANHO_DA_CHAVE[versao, revisao] or _inteiro(protecao, b"Length", 40) // 8
    if not 5 <= quantos <= 16 or (versao == 4 and not _chave_de_128(protecao)):
        return None
    documento = _identificador(final)
    material = _ENCHIMENTO + dono[:32]
    material += (_inteiro(protecao, b"P") & 0xFFFFFFFF).to_bytes(4, "little") + documento
    if revisao == 4 and re.search(rb"/EncryptMetadata" + _ESPACO + rb"false", protecao):
        material += b"\xff" * 4
    chave = _md5(material)
    if revisao == 2:
        return _rc4(chave[:quantos], _ENCHIMENTO) == usuario[:32]
    for _ in range(50):
        chave = _md5(chave[:quantos])
    prova = _md5(_ENCHIMENTO + documento)
    for volta in range(20):
        prova = _rc4(bytes(byte ^ volta for byte in chave[:quantos]), prova)
    return prova == usuario[:16]


# `(V, R)`: o tamanho da chave em bytes, ou 0 quando quem diz é o `/Length`. A da V1 é sempre de 40
# bits, ainda que o arquivo diga outra coisa.
_TAMANHO_DA_CHAVE = {(1, 2): 5, (1, 3): 5, (2, 3): 0, (4, 4): 16, (5, 5): 32, (5, 6): 32}


def _chave_de_128(protecao):
    """Na V4, os tamanhos escritos, no filtro e fora dele, são todos de 128 bits?"""
    escritos = re.findall(rb"/Length" + _ESPACOS + rb"(\d{1,10})", protecao)
    return all(int(tamanho) in (16, 128) for tamanho in escritos)


def _inteiro(trecho, nome, padrao=None):
    achado = re.search(rb"/" + nome + _ESPACOS + rb"(-?\d{1,10})", trecho)
    return int(achado[1]) if achado else padrao


def _cadeia(trecho, nome):
    achado = re.search(rb"/" + nome + _ESPACO + rb"(?=[(<])", trecho)
    if not achado:
        raise ValueError("cadeia que não se soube ler")
    return _texto(trecho, achado.end())


def _identificador(final):
    if b"/ID" not in final:
        return b""
    achado = re.search(rb"/ID" + _ESPACO + rb"\[" + _ESPACO + rb"(?=[(<])", final)
    if not achado:
        raise ValueError("identificador que não se soube ler")
    return _texto(final, achado.end())


def _texto(trecho, onde):
    """A cadeia que começa em `onde`: literal, entre parênteses, ou em hexadecimal."""
    if trecho[onde : onde + 1] == b"<":
        digitos = re.sub(rb"\s", b"", trecho[onde + 1 : trecho.index(b">", onde)])
        return bytes.fromhex((digitos + b"0" * (len(digitos) % 2)).decode())
    saida, fundo, i = bytearray(), 1, onde + 1
    while True:
        byte = trecho[i : i + 1]
        i += 1
        if not byte:
            raise ValueError("cadeia sem fim")
        if byte == b"\\":
            octal = re.match(rb"[0-7]{1,3}", trecho[i : i + 3])
            if octal:
                saida.append(int(octal[0], 8) & 255)
                i += len(octal[0])
            elif trecho[i : i + 1] in (b"\r", b"\n"):
                i += 2 if trecho[i : i + 2] == b"\r\n" else 1
            else:
                saida += _ESCAPES.get(trecho[i : i + 1], trecho[i : i + 1])
                i += 1
            continue
        fundo += (byte == b"(") - (byte == b")")
        if not fundo:
            return bytes(saida)
        saida += byte


def _md5(dados):
    return md5(dados, usedforsecurity=False).digest()


def _rc4(chave, dados):
    s, j, saida = list(range(256)), 0, bytearray()
    for i in range(256):
        j = (j + s[i] + chave[i % len(chave)]) % 256
        s[i], s[j] = s[j], s[i]
    i = j = 0
    for byte in dados:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        saida.append(byte ^ s[(s[i] + s[j]) % 256])
    return bytes(saida)


def _resumo_da_revisao_6(sal):
    resumo, rodada = sha256(sal).digest(), 0
    while True:
        cifra = Cipher(algorithms.AES(resumo[:16]), modes.CBC(resumo[16:32])).encryptor()
        cifrado = cifra.update(resumo * 64)
        resumo = (sha256, sha384, sha512)[sum(cifrado[:16]) % 3](cifrado).digest()
        rodada += 1
        if rodada >= 64 and cifrado[-1] <= rodada - 32:
            return resumo[:32]
