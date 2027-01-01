"""Plugin do pytest: roda a suíte como se `aceitar` já chamasse a conferência leve.

uso, na cópia descartável: PYTHONPATH=<roteiros> pytest -p com_a_leve <testes>
Serve só para contar quantos testes de hoje usam um "PDF" que não é PDF. Nada do produto muda.
"""

import leve


def pytest_configure():
    import sys

    from processo_seletivo.shared import arquivos
    from processo_seletivo.shared.api.problems import DomainError

    original = arquivos.aceitar

    def aceitar(arquivo, **opcoes):
        original(arquivo, **opcoes)
        arquivo.seek(0)
        veredito, motivo = leve.conferir(arquivo.read())
        arquivo.seek(0)
        if veredito == "recusar":
            raise DomainError("file_incomplete", motivo, 422)

    arquivos.aceitar = aceitar
    for modulo in list(sys.modules.values()):
        if getattr(modulo, "aceitar", None) is original:
            modulo.aceitar = aceitar
