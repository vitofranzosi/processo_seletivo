"""Um PDF de uma página, pequeno e de verdade: o GPS recusa o que nenhum leitor abre (285)."""


def pdf_de(corpo=b"conteudo") -> bytes:
    """O `corpo` vai dentro do arquivo: dois corpos diferentes são dois arquivos diferentes."""
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(corpo), corpo),
    ]
    saida, onde = bytearray(b"%PDF-1.4\n"), []
    for numero, objeto in enumerate(objetos, 1):
        onde.append(len(saida))
        saida += b"%d 0 obj\n%s\nendobj\n" % (numero, objeto)
    indice = len(saida)
    saida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    saida += b"".join(b"%010d 00000 n \n" % posicao for posicao in onde)
    saida += b"trailer\n<< /Size %d /Root 1 0 R >>\n" % (len(objetos) + 1)
    return bytes(saida + b"startxref\n%d\n%%%%EOF\n" % indice)
