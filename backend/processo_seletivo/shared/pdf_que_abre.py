"""O PDF abre? O que dá para saber sem biblioteca nova e sem ler o documento (285).

O GPS conferia só o começo do arquivo, e aceitava o PDF cortado ao meio e o que pede senha: a
comissão descobria depois do prazo. Aqui se procuram as peças sem as quais nenhum leitor começa.

- **INCOMPLETO**: não há página, ou não há índice nem de onde refazê-lo.
- **PEDE_SENHA**: protegido, e a senha vazia não abre. O que só proíbe imprimir ou copiar abre.
- **DUVIDA**: o índice não está onde o final do arquivo diz, e algum leitor talvez o refaça; ou a
  proteção é de um tipo que não se sabe conferir.
- **ABRE**: nada disso. Não quer dizer legível, certo nem autêntico, e a tela não pode dizer isso.

**Nada é descomprimido**, e por isso o arquivo feito para travar não tem o que explorar. As
expressões têm custo linear, e o que se lê em laço tem teto. De onde saiu e o que não pega:
`doc/estudo-integridade-dos-pdfs-2027-01-01.md`.
"""

import re
from hashlib import md5, sha256, sha384, sha512

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ABRE, DUVIDA, INCOMPLETO, PEDE_SENHA = "ABRE", "DUVIDA", "INCOMPLETO", "PEDE_SENHA"

_FINAL = re.compile(rb"startxref[\s\0]{1,8}(\d{1,12})")
_ALVO = re.compile(rb"[\s\0]{0,8}(?:xref|\d{1,10}[\s\0]{1,4}\d{1,5}[\s\0]{1,4}obj)")
_INDICE_COMPRIMIDO = re.compile(rb"/Type[\s\0]{0,4}/XRef\b")
_PAGINA = re.compile(rb"/Type[\s\0]{0,4}/(?:Page\b|ObjStm\b)")
_PROTEGIDO = re.compile(rb"/Encrypt[\s\0]{0,4}(?:\d{1,10}[\s\0]{1,4}\d{1,5}[\s\0]{1,4}R\b|<<)")
_TRAILERS, _TRAILER_ATE = 50, 4096


def conferir(conteudo: bytes) -> str:
    """A situação de um arquivo que já se sabe começar por `%PDF-`."""
    if not _PAGINA.search(conteudo):
        return INCOMPLETO
    fim = conteudo.rfind(b"startxref")
    final = _FINAL.match(conteudo, fim) if fim >= 0 else None
    if not final or not _ALVO.match(conteudo, int(final[1])):
        return DUVIDA if _da_para_refazer(conteudo) else INCOMPLETO
    if _PROTEGIDO.search(conteudo):
        abre = _abre_sem_senha(conteudo)
        return DUVIDA if abre is None else ABRE if abre else PEDE_SENHA
    return ABRE


def _da_para_refazer(conteudo: bytes) -> bool:
    """Há um trailer com a raiz, ou um índice comprimido? É dali que um leitor refaz o perdido."""
    if _INDICE_COMPRIMIDO.search(conteudo):
        return True
    onde = len(conteudo)
    for _ in range(_TRAILERS):
        onde = conteudo.rfind(b"trailer", 0, onde)
        if onde < 0:
            return False
        if conteudo.find(b"/Root", onde, onde + _TRAILER_ATE) >= 0:
            return True
    return False


# --- A senha vazia abre? ------------------------------------------------------------------------
# As contas são as do formato (ISO 32000-2, 7.6.4): RC4 e MD5 nas revisões antigas, e SHA-2 com AES
# na 6. Não protegem nada aqui: só respondem o que qualquer leitor responde ao abrir.

_ENCHIMENTO = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")
_REFERENCIA = re.compile(rb"/Encrypt\s{0,4}(\d{1,10})\s{1,4}(\d{1,5})\s{1,4}R\b")
_ESCAPES = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}
_DICIONARIO_ATE = 8192


def _abre_sem_senha(conteudo: bytes) -> bool | None:
    """`None` quando não deu para saber: quem chama avisa, e não recusa."""
    try:
        return _conferir_a_senha_vazia(conteudo)
    except (IndexError, ValueError, TypeError):
        return None


def _conferir_a_senha_vazia(conteudo):
    numero, geracao = _REFERENCIA.findall(conteudo)[-1]
    cabeca = re.compile(rb"(?<!\d)%s\s{1,4}%s\s{1,4}obj" % (numero, geracao))
    onde = [achado.end() for achado in cabeca.finditer(conteudo)][-1]
    protecao = conteudo[onde : onde + _DICIONARIO_ATE].split(b"endobj")[0]
    if b"/Standard" not in protecao:
        return None  # Por certificado, e não por senha.
    revisao, u = _inteiro(protecao, b"R"), _cadeia(protecao, b"U")
    if revisao == 5:
        return sha256(u[32:40]).digest() == u[:32]
    if revisao == 6:
        return _resumo_da_revisao_6(u[32:40]) == u[:32]
    if revisao not in (2, 3, 4):
        return None
    documento = _identificador(conteudo)
    material = _ENCHIMENTO + _cadeia(protecao, b"O")[:32]
    material += (_inteiro(protecao, b"P") & 0xFFFFFFFF).to_bytes(4, "little") + documento
    if revisao == 4 and re.search(rb"/EncryptMetadata\s{0,4}false", protecao):
        material += b"\xff" * 4
    chave = _md5(material)
    if revisao == 2:
        return _rc4(chave[:5], _ENCHIMENTO) == u[:32]
    quantos = 16 if revisao == 4 else _inteiro(protecao, b"Length", 40) // 8
    if not 5 <= quantos <= 16:
        return None
    for _ in range(50):
        chave = _md5(chave[:quantos])
    prova = _md5(_ENCHIMENTO + documento)
    for volta in range(20):
        prova = _rc4(bytes(byte ^ volta for byte in chave[:quantos]), prova)
    return prova == u[:16]


def _inteiro(trecho, nome, padrao=None):
    achado = re.search(rb"/%s\s{0,4}(-?\d{1,10})" % nome, trecho)
    return int(achado[1]) if achado else padrao


def _cadeia(trecho, nome):
    return _texto(trecho, re.search(rb"/%s\s{0,4}(?=[(<])" % nome, trecho).end())


def _identificador(conteudo):
    achados = [m.end() for m in re.finditer(rb"/ID\s{0,4}\[\s{0,4}(?=[(<])", conteudo)]
    return _texto(conteudo[achados[-1] : achados[-1] + _DICIONARIO_ATE], 0) if achados else b""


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
