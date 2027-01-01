"""Tempo e memória de cada conferência, com arquivos de 10 MB normais e feitos para travar.

uso: python custo.py <saida.json>

Cada medida é um processo próprio, com prazo de 20 s e teto de 1,5 GB vigiado de fora. O tempo é o
da conferência, sem a partida do Python; a memória é o pico do processo menos o de um processo que
só lê o arquivo ("hoje"). Os arquivos hostis são feitos aqui e ficam numa pasta temporária.
"""

import json
import random
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

import psutil
from conferencias import TODAS

from amostra import foto_ficticia, jpeg

PRAZO, TETO = 20, 1536
AQUI = Path(__file__).resolve().parent
ALVO = 10 * 1024 * 1024 - 4096


def montar(objetos, raiz=b"/Root 1 0 R", extra=b""):
    partes, onde, posicao = [b"%PDF-1.5\n"], [], 9
    for i, objeto in enumerate(objetos, 1):
        inteiro = b"%d 0 obj\n" % i + objeto + b"\nendobj\n"
        onde.append(posicao)
        posicao += len(inteiro)
        partes.append(inteiro)
    partes.append(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1))
    partes.extend(b"%010d 00000 n \n" % p for p in onde)
    partes.append(b"trailer\n<< /Size %d %s %s >>\n" % (len(objetos) + 1, raiz, extra))
    partes.append(b"startxref\n%d\n%%%%EOF\n" % posicao)
    return b"".join(partes)


CATALOGO = b"<< /Type /Catalog /Pages 2 0 R >>"
UMA = b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"
PAGINA = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] >>"


def fluxo(dicionario, dados):
    return b"<< %s /Length %d >>\nstream\n" % (dicionario, len(dados)) + dados + b"\nendstream"


def zeros_comprimidos(gigabytes):
    c = zlib.compressobj(9)
    bloco = bytes(16 * 1024 * 1024)
    return b"".join(c.compress(bloco) for _ in range(gigabytes * 64)) + c.flush()


def fotos(quantas):
    """Fotos de celular, cada uma numa página, até perto de 10 MB."""
    foto = jpeg(foto_ficticia(9, (3000, 4000)), 85)
    while len(foto) * quantas > ALVO:
        quantas -= 1
    objetos = [CATALOGO, b""]
    for _ in range(quantas):
        n = len(objetos) + 1
        objetos.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R"
            b" /Resources << /XObject << /I %d 0 R >> >> >>" % (n + 1, n + 2)
        )
        objetos.append(fluxo(b"", b"q 595 0 0 842 0 0 cm /I Do Q"))
        imagem = (
            b"/Type /XObject /Subtype /Image /Width 3000 /Height 4000 /BitsPerComponent 8"
            b" /ColorSpace /DeviceRGB /Filter /DCTDecode"
        )
        objetos.append(fluxo(imagem, foto))
    filhos = b" ".join(b"%d 0 R" % (3 + 3 * i) for i in range(quantas))
    objetos[1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (filhos, quantas)
    return montar(objetos)


def bomba_no_objstm(gigabytes):
    """O catálogo mora num fluxo que, aberto, vira gigabytes de zeros."""
    cabeca = b"1 0 2 40 3 100 "
    corpo = CATALOGO.ljust(40) + UMA.ljust(60) + PAGINA + b" "
    c = zlib.compressobj(9)
    bloco = bytes(16 * 1024 * 1024)
    dados = c.compress(cabeca + corpo)
    dados += b"".join(c.compress(bloco) for _ in range(gigabytes * 64)) + c.flush()
    objstm = fluxo(b"/Type /ObjStm /N 3 /First %d /Filter /FlateDecode" % len(cabeca), dados)
    saida = b"%PDF-1.5\n4 0 obj\n" + objstm + b"\nendobj\n"
    linhas = b"\0\0\0\0\0\0" + b"".join(b"\2\0\0\0\4" + bytes([i]) for i in range(3))
    linhas += b"\1" + (9).to_bytes(4) + b"\0" + b"\1" + len(saida).to_bytes(4) + b"\0"
    tabela = fluxo(b"/Type /XRef /Size 6 /W [1 4 1] /Root 1 0 R", linhas)
    return saida + b"5 0 obj\n" + tabela + b"\nendobj\nstartxref\n%d\n%%%%EOF\n" % len(saida)


def bomba_no_indice(gigabytes):
    dados = zeros_comprimidos(gigabytes)
    d = b"/Type /XRef /Size 6 /W [1 4 1] /Root 1 0 R /Filter /FlateDecode"
    return b"%PDF-1.5\n5 0 obj\n" + fluxo(d, dados) + b"\nendobj\nstartxref\n9\n%%EOF\n"


def arvore_funda(niveis):
    objetos = [CATALOGO]
    for i in range(niveis):
        objetos.append(b"<< /Type /Pages /Kids [%d 0 R] /Count 1 >>" % (i + 3))
    return montar([*objetos, PAGINA])


def arquivos():
    yield "normal: fotos de celular", fotos(9)
    sorte = random.Random(1)
    yield (
        "normal: 120 mil objetos pequenos",
        montar(
            [CATALOGO, UMA, PAGINA]
            + [b"<< /N %d /A [1 2 3 (texto)] >>" % i for i in range(120_000)]
        ),
    )
    tudo = fotos(9)
    yield "cortado: 10 MB sem o final", tudo[:-2048]
    yield "cabeçalho e 10 MB aleatórios", b"%PDF-1.5\n" + sorte.randbytes(ALVO)
    yield "bomba: 4 GB num fluxo de objetos", bomba_no_objstm(4)
    yield "bomba: 4 GB no índice comprimido", bomba_no_indice(4)
    yield (
        "laço: páginas que apontam para si",
        montar([CATALOGO, UMA.replace(b"3 0", b"2 0"), PAGINA]),
    )
    laco = montar([CATALOGO, UMA, PAGINA])
    yield (
        "laço: índice que aponta para si",
        laco.replace(b"trailer\n<< ", b"trailer\n<< /Prev %d " % laco.rfind(b"xref\n0 ")),
    )
    yield (
        "350 mil objetos sem índice",
        b"%PDF-1.5\n"
        + b"".join(b"%d 0 obj\n<< /A 1 >>\nendobj\n" % i for i in range(4, 350_000))
        + b"1 0 obj\n"
        + CATALOGO
        + b"\nendobj\n2 0 obj\n"
        + UMA
        + b"\nendobj\n3 0 obj\n"
        + PAGINA
        + (b"\nendobj\ntrailer\n<< /Root 1 0 R /Size 350000 >>\n"),
    )
    yield "árvore de páginas com 100 mil níveis", arvore_funda(100_000)
    yield (
        "10 MB de colchetes abertos",
        montar([CATALOGO, UMA, PAGINA, b"[" * (ALVO - 1000)], extra=b"/Info 4 0 R"),
    )
    yield (
        "diz ter 2 bilhões de páginas",
        montar([CATALOGO, UMA.replace(b"/Count 1", b"/Count 2147483647"), PAGINA]),
    )
    yield (
        "1,3 milhão de páginas repetidas",
        montar(
            [
                CATALOGO,
                b"<< /Type /Pages /Kids [%s] /Count 1300000 >>" % (b"3 0 R " * 1_300_000),
                PAGINA,
            ]
        ),
    )
    quase = (
        b"trailer" * 1_000_000,
        b"startxref 1" * 100_000,
        (b"/Type" + b" " * 300 + b"/Encrypt 1 0 obj" + b" " * 300) * 3_000,
    )
    yield (
        "contra a leve: 1 milhão de quase-finais",
        (b"%PDF-1.5\n" + CATALOGO + PAGINA + b"".join(quase)),
    )


def medir(conferencia, caminho):
    comeco = time.perf_counter()
    processo = subprocess.Popen(
        [sys.executable, str(AQUI / "conferencias.py"), conferencia, str(caminho)],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    vigia, pico, parou = psutil.Process(processo.pid), 0, ""
    while processo.poll() is None:
        try:
            familia = [vigia, *vigia.children(recursive=True)]
            pico = max(pico, sum(p.memory_info().rss for p in familia) // 2**20)
        except psutil.Error:
            pass
        if time.perf_counter() - comeco > PRAZO:
            parou = f"passou de {PRAZO} s"
        elif pico > TETO:
            parou = f"passou de {TETO} MB em {time.perf_counter() - comeco:.1f} s"
        if parou:
            for p in familia:
                p.kill()
            break
        time.sleep(0.01)
    saida = processo.communicate()[0]
    if parou:
        return {"parou": parou, "pico_mb": pico}
    if processo.returncode:
        return {"parou": f"o processo caiu (código {processo.returncode})", "pico_mb": pico}
    veredito, motivo, ms = json.loads(saida)
    return {"diz": f"{veredito}: {motivo}" if motivo else veredito, "ms": ms, "pico_mb": pico}


def principal(destino):
    resultado = {}
    with tempfile.TemporaryDirectory() as pasta:
        for nome, conteudo in arquivos():
            caminho = Path(pasta) / "a.pdf"
            caminho.write_bytes(conteudo)
            linha = {"bytes": len(conteudo)}
            for conferencia in TODAS:
                linha[conferencia] = medir(conferencia, caminho)
            base = linha["hoje"]["pico_mb"]
            for conferencia in TODAS:
                linha[conferencia]["a_mais_mb"] = max(0, linha[conferencia]["pico_mb"] - base)
            resultado[nome] = linha
            print(nome, {c: v for c, v in linha.items() if c not in ("hoje",)}, flush=True)
    Path(destino).write_text(json.dumps(resultado, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    principal(sys.argv[1])
