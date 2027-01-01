"""Junta as medidas num `resultados.json` só, sem caminho de máquina nenhum.

uso: python resumir.py <comparacao.json> <custo.json> <senha.json> <resultados.json>
"""

import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path

import pikepdf

BIBLIOTECAS = ("pypdf", "pikepdf", "pypdfium2", "pyhanko", "reportlab", "pillow")


def principal(comparacao, custo, senha, destino):
    comparacao, custo, senha = (json.loads(Path(p).read_text()) for p in (comparacao, custo, senha))
    for linha in comparacao["arquivos"].values():
        linha["ve"] = " ".join(f"{m}={v}" for m, v in linha["ve"].items())
    saida = {
        "ambiente": {
            "python": platform.python_version(),
            "sistema": f"{platform.system()} {platform.machine()}",
            "qpdf": pikepdf.__libqpdf_version__,
            **{b: version(b) for b in BIBLIOTECAS},
        },
        **comparacao["resumo"],
        "senha.py contra o qpdf": senha,
        "custo com até 10 MB (ms, e MB a mais que só ler o arquivo)": custo,
        "arquivos": comparacao["arquivos"],
    }
    texto = json.dumps(saida, indent=1, ensure_ascii=False)
    assert "/Users/" not in texto and "/private/" not in texto
    Path(destino).write_text(texto + "\n")


if __name__ == "__main__":
    principal(*sys.argv[1:])
