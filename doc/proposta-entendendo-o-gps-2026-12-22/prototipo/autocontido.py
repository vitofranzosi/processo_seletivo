"""Junta o protótipo num arquivo só, para abrir fora do repositório ou mandar a alguém.

    python3 doc/proposta-entendendo-o-gps-2026-12-22/prototipo/autocontido.py

O `index.html` usa a folha e o roteador **de verdade** da Documentação, por caminho relativo: é o
que prova que as páginas cabem nela sem folha nova. Fora da pasta, esses caminhos não existem, e
este roteiro os embute. O arquivo gerado é cópia: edite o `index.html` e gere de novo.
"""

import re
from pathlib import Path

AQUI = Path(__file__).parent
DOCUMENTACAO = AQUI.parents[2] / "docs" / "visao-sistema"
SAIDA = AQUI.parent / "entendendo-o-gps-autocontido.html"


def main():
    texto = (AQUI / "index.html").read_text()

    def folha(m):
        return f"<style>\n{(AQUI / m.group(1)).resolve().read_text()}\n</style>"

    def roteiro(m):
        return f"<script>\n{(AQUI / m.group(1)).resolve().read_text()}\n</script>"

    texto = re.sub(r'<link rel="stylesheet" href="([^"]+)">', folha, texto)
    texto = re.sub(r'<script src="([^"]+)"></script>', roteiro, texto)
    texto = re.sub(r'<link rel="icon"[^>]*>\n', "", texto)
    # Fora do repositório não há Documentação ao lado: o link vira texto, para não abrir um erro.
    # No índice o item continua item, só sem destino: é a folha do índice que o desenha.
    texto = re.sub(r'(<li class="fora">)<a href="[^"]*">(.*?)</a>', r"\1<a>\2</a>", texto)
    texto = re.sub(
        r'<a (class="saida" )?href="\.\./\.\./\.\./docs/visao-sistema/index\.html#[^"]*">(.*?)</a>',
        lambda m: f'<div class="saida">{m.group(2)}</div>'
        if m.group(1)
        else f"<span>{m.group(2)}</span>",
        texto,
        flags=re.S,
    )
    # Para quem recebe o arquivo, ou o abre publicado: a descrição do que a página é.
    texto = texto.replace("<!doctype html>", "<!DOCTYPE html>", 1).replace(
        "</title>\n",
        "</title>\n"
        '<meta name="claude:search" content="Protótipo de quatro páginas introdutórias da '
        "documentação de um sistema de gestão de processos seletivos. Mostra quem faz o quê, a "
        "jornada do certame em diagramas de raias, os conceitos encadeados e o que muda de um "
        'Edital para outro. Lê-se pelo índice lateral, em tema claro ou escuro.">\n',
        1,
    )
    assert "../../../docs" not in texto, "sobrou caminho relativo para a Documentação"
    assert DOCUMENTACAO.exists()
    SAIDA.write_text(texto)
    print(f"{SAIDA.name}: {len(texto) // 1024} KiB")


if __name__ == "__main__":
    main()
