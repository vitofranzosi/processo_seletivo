"""As conferências comparadas, todas com a mesma resposta: (recusar | avisar | ok, motivo).

uso: python conferencias.py <nome> <arquivo>      uma vez, para o custo.py
"""

import io
import json
import logging
import re
import subprocess
import sys
import time

import leve as _leve
import senha as _senha


def hoje(b):
    return ("ok", "") if b.startswith(b"%PDF-") else ("recusar", "não é PDF")


def leve(b):
    return _leve.conferir(b)


def proposta(b):
    """A leve, e a pergunta exata sobre a senha quando ela diz que o arquivo é protegido."""
    veredito, motivo = _leve.conferir(b)
    if motivo != "protegido":
        return veredito, motivo
    abre = _senha.abre_sem_senha(b)
    if abre is None:
        return "avisar", motivo
    return ("ok", "") if abre else ("recusar", "pede senha")


def pypdf(b):
    import pypdf as biblioteca

    avisos = []

    class Ouvinte(logging.Handler):
        def emit(self, registro):
            avisos.append(registro.getMessage())

    registro, ouvinte = logging.getLogger("pypdf"), Ouvinte()
    registro.handlers, registro.propagate = [ouvinte], False
    try:
        leitor = biblioteca.PdfReader(io.BytesIO(b), strict=False)
        if leitor.is_encrypted and not leitor.decrypt(""):
            return "recusar", "pede senha"
        if not len(leitor.pages):
            return "recusar", "sem nenhuma página"
        leitor.pages[0].get_object()
    except Exception as erro:
        return "recusar", f"não abre: {type(erro).__name__}"
    return ("avisar", avisos[0][:60]) if avisos else ("ok", "")


def _qpdf(b, conferir_tudo):
    import pikepdf

    logging.getLogger("pikepdf").setLevel(logging.CRITICAL)
    try:
        with pikepdf.open(io.BytesIO(b), suppress_warnings=True) as pdf:
            if not len(pdf.pages):
                return "recusar", "sem nenhuma página"
            avisos = pdf.check_pdf_syntax() if conferir_tudo else pdf.get_warnings()
    except pikepdf.PasswordError:
        return "recusar", "pede senha"
    except Exception as erro:
        return "recusar", f"não abre: {type(erro).__name__}"
    return ("avisar", re.sub(r"^.*?>(: |, )", "", str(avisos[0]))[:60]) if avisos else ("ok", "")


def pikepdf_abrir(b):
    return _qpdf(b, False)


def pikepdf_com_limites(b):
    """Com o teto de memória e de itens que a própria biblioteca oferece, e que vem desligado."""
    import pikepdf

    pikepdf.settings.set_qpdf_limits(
        flate_max_memory=64 * 1024 * 1024,
        parser_max_container_size=100_000,
        doc_max_warnings=50,
    )
    return _qpdf(b, False)


def pikepdf_check(b):
    return _qpdf(b, True)


def pdfium(b):
    import pypdfium2

    try:
        documento = pypdfium2.PdfDocument(b)
    except pypdfium2.PdfiumError as erro:
        return "recusar", "pede senha" if "assword" in str(erro) else "não abre"
    try:
        if not len(documento):
            return "recusar", "sem nenhuma página"
        documento[0]
    except Exception:
        return "recusar", "a primeira página não abre"
    return "ok", ""


def pdfinfo(b):
    r = subprocess.run(["pdfinfo", "-"], input=b, capture_output=True, timeout=60)
    if r.returncode:
        return "recusar", "pede senha" if b"ncorrect password" in r.stderr else "não abre"
    if b"\nPages:           0\n" in r.stdout:
        return "recusar", "sem nenhuma página"
    return (
        ("avisar", r.stderr.splitlines()[0].decode(errors="replace")[:60])
        if r.stderr
        else (
            "ok",
            "",
        )
    )


TODAS = {
    "hoje": hoje,
    "leve": leve,
    "leve + senha": proposta,
    "pypdf": pypdf,
    "pikepdf (abrir)": pikepdf_abrir,
    "pikepdf (com limites)": pikepdf_com_limites,
    "pikepdf (check)": pikepdf_check,
    "pypdfium2": pdfium,
    "poppler (pdfinfo)": pdfinfo,
}

if __name__ == "__main__":
    with open(sys.argv[2], "rb") as arquivo:
        conteudo = arquivo.read()
    TODAS[sys.argv[1]](b"%PDF-1.4\n")  # carrega a biblioteca antes de contar
    comeco = time.perf_counter()
    resposta = TODAS[sys.argv[1]](conteudo)
    print(json.dumps([*resposta, round((time.perf_counter() - comeco) * 1000, 1)]))
