"""Monta a amostra do estudo: PDFs legítimos e danificados, todos do repositório ou gerados aqui.

uso: python amostra.py <raiz do repositório> <pasta da amostra>

Três grupos, e o nome do arquivo diz o grupo:
  legitimo/   abre e mostra tudo; recusar qualquer um é falso positivo
  estranho/   inteiro, mas fora do comum (lixo antes ou depois, final incompleto, xref errado)
  dano/       perdeu conteúdo, pede senha, ou não é documento

Nenhum documento pessoal: os do repositório já são públicos, e os gerados são fictícios.
"""

import io
import json
import random
import re
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pikepdf
from PIL import Image, ImageDraw

RAMO_DO_CELULAR = "origin/claude/digitalizacao-pelo-celular-60da49"
PASTA_DO_CELULAR = "doc/estudo-digitalizacao-pelo-celular-2027-01-01/exemplos/"
ED = "docs/libras/editais/"
FOCAL = "docs/libras/comparacao-focalizada/fontes/"

# Uma base de cada produtor que o repositório tem, todas curtas, para desenhar todas as páginas.
BASES_DO_REPOSITORIO = {
    "gps": "specs/178-documentos-em-pdfa/demonstracao/exemplares/resultado.pdf",
    "libreoffice": ED + "edital-28-2026/fonte/consulta-2026-10-11/comunicado-inicio-do-curso.pdf",
    "googledocs": ED + "edital-28-2026/fonte/consulta-2026-10-11/anexo-V-pertencimento-etnico.pdf",
    "objstm-linearizado": FOCAL + "edital-19-2026/cronograma.pdf",
    "linearizado": FOCAL + "edital-46-2026/errata-III-2026-09-14.pdf",
    "ilovepdf": ED + "edital-59-2026/fonte/consulta-2026-10-11/anexo-II-requerimento.pdf",
}
CORTES = (1, 10, 25, 50, 75, 90, 99)


def do_git(raiz, *argumentos):
    return subprocess.run(["git", "-C", raiz, *argumentos], check=True, capture_output=True).stdout


def salvo(pdf, **opcoes):
    saida = io.BytesIO()
    pdf.save(saida, **opcoes)
    return saida.getvalue()


def foto_ficticia(semente, tamanho=(1240, 1754), ruido=True):
    """Uma folha com linhas de texto e grão de câmera — fictícia, e pesada como foto de verdade."""
    sorte = random.Random(semente)
    imagem = Image.new("RGB", tamanho, (236, 232, 224))
    lapis = ImageDraw.Draw(imagem)
    for linha in range(40):
        texto = " ".join(
            "".join(sorte.choices("aeiourstmnl", k=sorte.randint(3, 9))) for _ in range(9)
        )
        lapis.text((90, 90 + linha * 40), texto, fill=(30, 30, 40), font_size=24)
    if ruido:
        grao = Image.effect_noise(tamanho, 24).convert("RGB")
        imagem = Image.blend(imagem, grao, 0.12)
    return imagem


def jpeg(imagem, qualidade=80):
    saida = io.BytesIO()
    imagem.save(saida, "JPEG", quality=qualidade)
    return saida.getvalue()


def pelo_quartz(trabalho):
    """O motor de PDF do iPhone é o do macOS: dois JPEG viram um PDF pelo PDFKit."""
    fotos = []
    for n in (1, 2):
        caminho = trabalho / f"foto-{n}.jpg"
        caminho.write_bytes(jpeg(foto_ficticia(n)))
        fotos.append(str(caminho))
    saida = trabalho / "quartz.pdf"
    codigo = (
        "import PDFKit\nimport AppKit\nlet a = CommandLine.arguments\nlet d = PDFDocument()\n"
        "for (i, f) in a[2...].enumerated() {"
        " d.insert(PDFPage(image: NSImage(contentsOfFile: f)!)!, at: i) }\n"
        "d.write(toFile: a[1])\n"
    )
    (trabalho / "montar.swift").write_text(codigo)
    subprocess.run(
        ["swift", str(trabalho / "montar.swift"), str(saida), *fotos], check=True, timeout=120
    )
    return saida.read_bytes()


def pelo_skia(trabalho):
    """O "imprimir em PDF" do Chrome. O Android usa a mesma biblioteca, o Skia."""
    import base64

    from playwright.sync_api import sync_playwright

    figura = base64.b64encode(jpeg(foto_ficticia(3, (900, 600)))).decode()
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        pagina = navegador.new_page()
        pagina.set_content(
            f"<h1>Declaração fictícia</h1><p>{'texto de exemplo ' * 300}</p>"
            f"<img width=600 src='data:image/jpeg;base64,{figura}'><p>{'mais texto ' * 500}</p>"
        )
        bytes_ = pagina.pdf(format="A4")
        navegador.close()
    return bytes_


def assinar(conteudo, campo):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
    from pyhanko.sign import signers

    chave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nome = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Assinante Ficticio")])
    agora = datetime.now(UTC)
    certificado = (
        x509.CertificateBuilder()
        .subject_name(nome)
        .issuer_name(nome)
        .public_key(chave.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(agora - timedelta(days=1))
        .not_valid_after(agora + timedelta(days=365))
        .add_extension(
            x509.KeyUsage(True, True, False, False, False, False, False, False, False), True
        )
        .sign(chave, hashes.SHA256())
    )
    pfx = serialization.pkcs12.serialize_key_and_certificates(
        b"ficticio", chave, certificado, None, serialization.NoEncryption()
    )
    signatario = signers.SimpleSigner.load_pkcs12_data(pfx, other_certs=[], passphrase=None)
    escritor = IncrementalPdfFileWriter(io.BytesIO(conteudo), strict=False)
    return signers.sign_pdf(
        escritor, signers.PdfSignatureMetadata(field_name=campo), signer=signatario
    ).getvalue()


def com_senha(conteudo, *, abrir, r):
    with pikepdf.open(io.BytesIO(conteudo)) as pdf:
        return salvo(
            pdf,
            encryption=pikepdf.Encryption(
                user=abrir,
                owner="dono-ficticio",
                R=r,
                aes=r >= 4,
                metadata=r >= 4,
                allow=pikepdf.Permissions(extract=False, modify_other=False),
            ),
        )


def sem_objetos_no_final(conteudo):
    """Até o começo da última tabela: todos os objetos estão lá, e o índice não."""
    alvo = int(re.findall(rb"startxref\s+(\d+)", conteudo)[-1])
    return conteudo[:alvo] if alvo > len(conteudo) * 0.5 else None


def danos(nome, b):
    n = len(b)
    meio = n // 2
    for corte in CORTES:
        yield f"dano/cortado-{corte:02d}--{nome}", b[: n * corte // 100]
    yield f"dano/falta-1KB--{nome}", b[:-1024]
    yield f"dano/zeros-da-metade-ao-fim--{nome}", b[:meio] + bytes(n - meio)
    yield f"dano/buraco-de-zeros-10pc--{nome}", b[:meio] + bytes(n // 10) + b[meio + n // 10 :]
    yield f"dano/quebras-de-linha-trocadas--{nome}", b.replace(b"\n", b"\r\n")
    yield (
        f"dano/gravado-como-texto--{nome}",
        b.decode("utf-8", errors="replace").encode("utf-8"),
    )


def estranhos(nome, b):
    final = b.rstrip(b"\r\n\0 ")
    yield f"estranho/sem-EOF--{nome}", final.removesuffix(b"%%EOF").rstrip()
    yield f"estranho/faltam-10-bytes--{nome}", final[:-10]
    inteiro_sem_indice = sem_objetos_no_final(b)
    if inteiro_sem_indice:
        yield f"estranho/sem-indice--{nome}", inteiro_sem_indice
    yield f"estranho/startxref-errado--{nome}", re.sub(rb"(startxref\s+)\d+", rb"\g<1>7", b)
    yield f"estranho/lixo-antes-20B--{nome}", b"HTTP/1.1 200 OK\r\n\r\n\n" + b
    yield f"estranho/lixo-antes-900B--{nome}", b"x" * 899 + b"\n" + b
    yield f"estranho/lixo-antes-2KB--{nome}", b"x" * 2047 + b"\n" + b
    yield f"estranho/lixo-depois-4KB-zeros--{nome}", b + bytes(4096)
    yield f"estranho/lixo-depois-html--{nome}", b + b"<!-- rodape -->\n" * 200


def sinteticos():
    def monta(objetos, raiz=b"/Root 1 0 R", fim=True):
        corpo, onde = b"%PDF-1.4\n", []
        for i, objeto in enumerate(objetos, 1):
            onde.append(len(corpo))
            corpo += b"%d 0 obj\n" % i + objeto + b"\nendobj\n"
        tabela = len(corpo)
        corpo += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
        corpo += b"".join(b"%010d 00000 n \n" % p for p in onde)
        corpo += b"trailer\n<< /Size %d %s >>\n" % (len(objetos) + 1, raiz)
        return corpo + (b"startxref\n%d\n%%%%EOF\n" % tabela if fim else b"")

    catalogo = b"<< /Type /Catalog /Pages 2 0 R >>"
    yield "dano/so-o-cabecalho-9B", b"%PDF-1.4\n"
    yield "dano/17-bytes", b"%PDF-1.4\nconteudo"
    yield "dano/cabecalho-e-EOF", b"%PDF-1.4\n% demonstracao\n%%EOF\n"
    yield "dano/cabecalho-e-aleatorio", b"%PDF-1.4\n" + random.Random(7).randbytes(50_000)
    yield "dano/pagina-html-com-cabecalho", b"%PDF-1.4\n" + b"<html><p>Erro 500</p></html>\n" * 50
    yield "dano/sem-paginas", monta([catalogo, b"<< /Type /Pages /Kids [] /Count 0 >>"])
    yield (
        "dano/diz-que-tem-pagina-e-nao-tem",
        monta([catalogo, b"<< /Type /Pages /Kids [9 0 R] /Count 1 >>"]),
    )
    yield "dano/sem-catalogo", monta([b"<< /Type /Font >>"], raiz=b"")


def principal(raiz, destino):
    destino = Path(destino)
    for pasta in ("legitimo", "estranho", "dano", "_trabalho"):
        (destino / pasta).mkdir(parents=True, exist_ok=True)
    referencia = {}

    def guarda(nome, conteudo, base=""):
        (destino / f"{nome}.pdf").write_bytes(conteudo)
        referencia[nome] = base

    vistos = set()
    nomes = do_git(raiz, "ls-files", "-z").decode().split("\0")
    for numero, nome in enumerate(n for n in nomes if n.lower().endswith(".pdf")):
        b = (Path(raiz) / nome).read_bytes()
        if hash(b) not in vistos:
            vistos.add(hash(b))
            guarda(f"legitimo/repo-{numero:03d}", b)
    bases = {n: (Path(raiz) / c).read_bytes() for n, c in BASES_DO_REPOSITORIO.items()}

    lista = do_git(raiz, "ls-tree", "--name-only", RAMO_DO_CELULAR, PASTA_DO_CELULAR).decode()
    for caminho in lista.split():
        if caminho.endswith(".pdf"):
            b = do_git(raiz, "show", f"{RAMO_DO_CELULAR}:{caminho}")
            nome = Path(caminho).stem
            guarda(f"legitimo/celular-{nome}", b)
            if nome in ("certidao-com-sombra-B", "identidade-frente-e-verso-B"):
                bases[f"celular-{nome}"] = b

    trabalho = destino / "_trabalho"
    bases["quartz"] = pelo_quartz(trabalho)
    bases["chrome"] = pelo_skia(trabalho)
    duas = [foto_ficticia(n) for n in (4, 5)]
    saida = io.BytesIO()
    duas[0].save(saida, "PDF", save_all=True, append_images=duas[1:])
    bases["pillow"] = saida.getvalue()
    bases["assinado"] = assinar(bases["gps"], "A1")

    for nome, b in bases.items():
        guarda(f"legitimo/base--{nome}", b)

    # Variações legítimas, sobre três bases de estrutura diferente.
    for nome in ("gps", "objstm-linearizado", "quartz"):
        b = bases[nome]
        with pikepdf.open(io.BytesIO(b)) as pdf:
            guarda(f"legitimo/linearizado--{nome}", salvo(pdf, linearize=True))
            compacto = salvo(pdf, object_stream_mode=pikepdf.ObjectStreamMode.generate)
            guarda(f"legitimo/objstm--{nome}", compacto)
            guarda(f"legitimo/v2.0--{nome}", salvo(pdf, force_version="2.0"))
        for r in (3, 4, 6):
            guarda(f"legitimo/so-permissoes-R{r}--{nome}", com_senha(b, abrir="", r=r))
            guarda(f"dano/senha-de-abertura-R{r}--{nome}", com_senha(b, abrir="segredo", r=r))
        guarda(f"legitimo/assinado-sobre-objstm--{nome}", assinar(compacto, "A1"))
        guarda(f"legitimo/duas-assinaturas--{nome}", assinar(assinar(b, "A1"), "A2"))

    for nome, b in bases.items():
        for rotulo, conteudo in (*danos(nome, b), *estranhos(nome, b)):
            guarda(rotulo, conteudo, f"legitimo/base--{nome}")
    for rotulo, conteudo in sinteticos():
        guarda(rotulo, conteudo)
    (destino / "referencia.json").write_text(json.dumps(referencia, indent=1, ensure_ascii=False))
    print({g: sum(k.startswith(g) for k in referencia) for g in ("legitimo", "estranho", "dano")})


if __name__ == "__main__":
    principal(*sys.argv[1:])
