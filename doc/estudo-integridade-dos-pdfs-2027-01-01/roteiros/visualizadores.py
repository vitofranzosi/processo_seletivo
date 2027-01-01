"""O que a pessoa e a comissão veriam: cada arquivo aberto por quatro motores de verdade.

uso: python visualizadores.py <amostra> <node_modules com pdfjs-dist> <saida.json>

  chrome   PDFium, o do Chrome e do Edge (pypdfium2)
  firefox  pdf.js
  iphone   PDFKit, o do iPhone e do Mac
  linux    poppler, o dos leitores do Linux (pdftoppm)

Cada página vira uma miniatura, comparada com a da mesma página do arquivo de origem, no mesmo
motor: "inteiro" é toda página igual; "parte" é mostrar alguma coisa, mas não tudo; "nada" é não
abrir, pedir senha ou só mostrar páginas em branco.
"""

import json
import multiprocessing
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy

LARGURA, ALTURA, MAXIMO = 240, 340, 4
DIFERENTE, TOLERADO = 60, 0.01
AQUI = Path(__file__).resolve().parent


def pelo_chrome(tarefa):
    import pypdfium2

    identidade, caminho, saida = tarefa
    try:
        documento = pypdfium2.PdfDocument(caminho)
    except pypdfium2.PdfiumError as erro:
        return identidade, {"abre": False, "paginas": 0, "senha": "assword" in str(erro)}
    paginas, erro_na_pagina = [], ""
    for i in range(min(len(documento), MAXIMO)):
        try:
            imagem = documento[i].render(scale=1, grayscale=True).to_pil()
            imagem = imagem.convert("L").resize((LARGURA, ALTURA))
            paginas.append(imagem.tobytes())
        except Exception as erro:
            erro_na_pagina = str(erro)[:80]
            paginas.append(b"\xff" * (LARGURA * ALTURA))
    (saida / f"{identidade}.bin").write_bytes(b"".join(paginas))
    return identidade, {"abre": True, "paginas": len(documento), "erroNaPagina": erro_na_pagina}


def pelo_linux(tarefa):
    identidade, caminho, saida = tarefa
    with tempfile.TemporaryDirectory() as pasta:
        r = subprocess.run(
            ["pdftoppm", "-gray", "-l", str(MAXIMO), "-scale-to-x", str(LARGURA)]
            + ["-scale-to-y", str(ALTURA), caminho, f"{pasta}/p"],
            capture_output=True,
            timeout=60,
        )
        imagens = [f.read_bytes() for f in sorted(Path(pasta).glob("*.pgm"))]
    # Página quebrada sai do poppler com outro tamanho: conta como página em branco.
    branca = b"\xff" * (LARGURA * ALTURA)
    bruto = b"".join(i[-len(branca) :] if len(i) > len(branca) else branca for i in imagens)
    (saida / f"{identidade}.bin").write_bytes(bruto)
    senha = b"ncorrect password" in r.stderr
    return identidade, {"abre": bool(imagens), "paginas": len(imagens), "senha": senha}


def em_lote(comando, tarefas):
    """Um processo por lote: se ele cair num arquivo, o lote segue do seguinte, e a queda conta."""
    respostas, resto = {}, list(tarefas)
    while resto:
        entrada = "".join(f"{i}\t{c}\n" for i, c, _ in resto)
        r = subprocess.run(comando, input=entrada, capture_output=True, text=True, timeout=300)
        for linha in r.stdout.splitlines():
            if "\t" in linha:
                identidade, dados = linha.split("\t", 1)
                respostas[identidade] = json.loads(dados)
        resto = [t for t in resto if t[0] not in respostas]
        if resto:
            respostas[resto[0][0]] = {"abre": False, "paginas": 0, "caiu": True}
            resto = resto[1:]
    return respostas


def repartido(comando, tarefas, n=6):
    with ThreadPoolExecutor(n) as quadro:
        juntas = {}
        for parte in quadro.map(lambda k: em_lote(comando, tarefas[k::n]), range(n)):
            juntas |= parte
        return juntas


def paginas_de(caminho):
    if not caminho.exists() or not caminho.stat().st_size:
        return numpy.zeros((0, ALTURA, LARGURA), dtype=numpy.uint8)
    return numpy.fromfile(caminho, dtype=numpy.uint8).reshape(-1, ALTURA, LARGURA)


def o_que_se_ve(resposta, original, vistas, esperadas):
    if not resposta["abre"] or not len(vistas):
        return "nada"
    com_tinta = (vistas < 200).any(axis=(1, 2)).any()
    if esperadas is None:
        return "inteiro" if com_tinta else "nada"
    if not com_tinta:
        return "nada"
    if resposta["paginas"] != original["paginas"] or len(vistas) != len(esperadas):
        return "parte"
    fora = (numpy.abs(vistas.astype(int) - esperadas.astype(int)) > DIFERENTE).mean(axis=(1, 2))
    return "inteiro" if (fora <= TOLERADO).all() else "parte"


def principal(amostra, modulos, destino):
    amostra = Path(amostra)
    referencia = json.loads((amostra / "referencia.json").read_text())
    vistas = Path(tempfile.mkdtemp(prefix="vistas-"))
    nomes = {nome: nome.replace("/", "_") for nome in referencia}
    resultado = {nome: {} for nome in referencia}
    lado = [str(LARGURA), str(ALTURA), str(MAXIMO)]
    subprocess.run(
        ["swiftc", "-O", str(AQUI / "quartz.swift"), "-o", str(vistas / "q")], check=True
    )
    motores = {
        "chrome": None,
        "linux": None,
        "iphone": [str(vistas / "q"), str(vistas / "iphone"), *lado],
        "firefox": ["node", str(AQUI / "pdfjs.mjs"), modulos, str(vistas / "firefox"), *lado],
    }
    for motor, comando in motores.items():
        pasta = vistas / motor
        pasta.mkdir()
        tarefas = [(nomes[n], str(amostra / f"{n}.pdf"), pasta) for n in referencia]
        if comando:
            respostas = repartido(comando, tarefas)
        elif motor == "chrome":
            with multiprocessing.Pool(os.cpu_count()) as quadro:
                respostas = dict(quadro.map(pelo_chrome, tarefas, chunksize=8))
        else:
            with ThreadPoolExecutor(os.cpu_count()) as quadro:
                respostas = dict(quadro.map(pelo_linux, tarefas))
        for nome, base in referencia.items():
            esperadas = paginas_de(pasta / f"{nomes[base]}.bin") if base else None
            resposta = respostas[nomes[nome]]
            resposta["ve"] = o_que_se_ve(
                resposta,
                respostas.get(nomes.get(base)),
                paginas_de(pasta / f"{nomes[nome]}.bin"),
                esperadas,
            )
            resultado[nome][motor] = {k: v for k, v in resposta.items() if v or k == "paginas"}
        print(motor, flush=True)
    Path(destino).write_text(json.dumps(resultado, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    principal(*sys.argv[1:])
