"""O arquivo protegido abre sem digitar senha? Sem biblioteca nova: `hashlib` e a `cryptography`,
que o projeto já tem.

Responde True (só restringe imprimir ou copiar, e abre), False (pede senha para abrir) ou None
(não deu para saber: o chamador avisa, e não recusa). Cobre as proteções por senha do formato, as
revisões 2 a 6; a proteção por certificado responde None.
"""

import re
from hashlib import md5, sha256, sha384, sha512

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ENCHIMENTO = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")
REFERENCIA = re.compile(rb"/Encrypt\s{0,4}(\d{1,10})\s{1,4}(\d{1,5})\s{1,4}R\b")
ESCAPES = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}
LIMITE = 8192


def _texto(b, onde):
    """A cadeia que começa em `onde`, literal entre parênteses ou em hexadecimal."""
    if b[onde : onde + 1] == b"<":
        digitos = re.sub(rb"\s", b"", b[onde + 1 : b.index(b">", onde)])
        return bytes.fromhex((digitos + b"0" * (len(digitos) % 2)).decode())
    saida, fundo, i = bytearray(), 1, onde + 1
    while True:
        c = b[i : i + 1]
        i += 1
        if c == b"\\":
            octal = re.match(rb"[0-7]{1,3}", b[i : i + 3])
            if octal:
                saida.append(int(octal[0], 8) & 255)
                i += len(octal[0])
            elif b[i : i + 1] in b"\r\n":
                i += 2 if b[i : i + 2] == b"\r\n" else 1
            else:
                saida += ESCAPES.get(b[i : i + 1], b[i : i + 1])
                i += 1
            continue
        fundo += (c == b"(") - (c == b")")
        if not fundo:
            return bytes(saida)
        if not c:
            raise ValueError("cadeia sem fim")
        saida += c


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
    k, rodada = sha256(sal).digest(), 0
    while True:
        cifra = Cipher(algorithms.AES(k[:16]), modes.CBC(k[16:32])).encryptor()
        e = cifra.update(k * 64)
        k = (sha256, sha384, sha512)[sum(e[:16]) % 3](e).digest()
        rodada += 1
        if rodada >= 64 and e[-1] <= rodada - 32:
            return k[:32]


def abre_sem_senha(b: bytes) -> bool | None:
    try:
        numero, geracao = REFERENCIA.findall(b)[-1]
        cabeca = re.compile(rb"(?<!\d)%s\s{1,4}%s\s{1,4}obj" % (numero, geracao))
        onde = [m.end() for m in cabeca.finditer(b)][-1]
        d = b[onde : onde + LIMITE]
        d = d[: d.index(b"endobj")] if b"endobj" in d else d

        def inteiro(nome, padrao=None):
            achado = re.search(rb"/%s\s{0,4}(-?\d{1,10})" % nome, d)
            return int(achado[1]) if achado else padrao

        def cadeia(nome):
            achado = re.search(rb"/%s\s{0,4}(?=[(<])" % nome, d)
            return _texto(d, achado.end())

        if b"/Standard" not in d:
            return None
        r, u = inteiro(b"R"), cadeia(b"U")
        if r == 5:
            return sha256(u[32:40]).digest() == u[:32]
        if r == 6:
            return _resumo_da_revisao_6(u[32:40]) == u[:32]
        if r not in (2, 3, 4):
            return None
        quantos = 5 if r == 2 else 16 if r == 4 else inteiro(b"Length", 40) // 8
        achado = [m.end() for m in re.finditer(rb"/ID\s{0,4}\[\s{0,4}(?=[(<])", b)]
        documento = _texto(b, achado[-1]) if achado else b""
        material = ENCHIMENTO + cadeia(b"O")[:32]
        material += (inteiro(b"P") & 0xFFFFFFFF).to_bytes(4, "little") + documento
        if r == 4 and re.search(rb"/EncryptMetadata\s{0,4}false", d):
            material += b"\xff" * 4
        chave = md5(material).digest()
        if r == 2:
            return _rc4(chave[:5], ENCHIMENTO) == u[:32]
        for _ in range(50):
            chave = md5(chave[:quantos]).digest()
        x = md5(ENCHIMENTO + documento).digest()
        for i in range(20):
            x = _rc4(bytes(c ^ i for c in chave[:quantos]), x)
        return x == u[:16]
    except (IndexError, ValueError, TypeError, AttributeError):
        return None
