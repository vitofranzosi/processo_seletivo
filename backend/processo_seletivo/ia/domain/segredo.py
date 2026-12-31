"""Um texto que não se mostra (252, FR-15615).

A página de erro da depuração e o `repr` de um dicionário escrevem as variáveis locais de cada
função. Quem carrega a chave em claro a carrega nisto: vale como texto para montar o cabeçalho, e
aparece como `<segredo>` em qualquer outro lugar.
"""


class Segredo(str):
    __slots__ = ()

    def __repr__(self):
        return "<segredo>"
