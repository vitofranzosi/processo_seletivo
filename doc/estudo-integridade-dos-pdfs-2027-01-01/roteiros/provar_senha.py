"""Confere `senha.py` contra o qpdf em arquivos cifrados aqui: cada revisão, com e sem senha.

uso: python provar_senha.py <saida.json>
"""

import collections
import io
import json
import sys
from pathlib import Path

import pikepdf
from senha import abre_sem_senha

VEZES = 60


def principal(destino):
    placar = collections.defaultdict(collections.Counter)
    for r in (2, 3, 4, 5, 6):
        for senha in ("", "segredo"):
            for vez in range(VEZES):
                pdf = pikepdf.new()
                pdf.add_blank_page(page_size=(200 + vez, 300))
                saida = io.BytesIO()
                pdf.save(
                    saida,
                    encryption=pikepdf.Encryption(
                        user=senha,
                        owner=f"dono-{vez}",
                        R=r,
                        aes=r >= 4,
                        metadata=r >= 4 and vez % 2 == 0,
                        allow=pikepdf.Permissions(extract=bool(vez % 3)),
                    ),
                    object_stream_mode=pikepdf.ObjectStreamMode.generate
                    if vez % 2
                    else pikepdf.ObjectStreamMode.disable,
                )
                resposta = abre_sem_senha(saida.getvalue())
                certo = {True: "acertou", False: "errou"}[resposta == (not senha)]
                placar[f"revisão {r}"]["não soube" if resposta is None else certo] += 1
    Path(destino).write_text(json.dumps(placar, indent=1, ensure_ascii=False))
    print(json.dumps(placar, ensure_ascii=False))


if __name__ == "__main__":
    principal(sys.argv[1])
