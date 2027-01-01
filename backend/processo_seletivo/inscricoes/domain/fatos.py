"""O que cabe num dado exigido pelo Edital, antes de ele congelar (278).

O valor nasce no envio e não muda mais (015, FR-060), e é ele que ordena e desempata. Até aqui só a
**forma** era conferida: "-5" meses e nascimento no ano 200 entravam, e um número maior que a coluna
derrubava o envio com erro 500.

Os limites são os do **tipo**, e não os de cada Edital: o que é pouco ou muito tempo de experiência
é da comissão. Data futura passa, porque o dado pode ser o de algo que ainda vai acontecer.
"""

from datetime import date

MENOR_DATA = date(1900, 1, 1)
MAIOR_DATA = date(9999, 12, 31)
#: O teto é o da coluna (`ValorDeFato.valor_inteiro`).
MAIOR_INTEIRO = 2_147_483_647


class ForaDoLimite(ValueError):
    """A forma está certa, e o valor não cabe. A mensagem completa a frase "Confira <o dado>:"."""


def ler(tipo, bruto):
    """A data ou o número. `ForaDoLimite` quando se sabe o que há de errado, ou `ValueError`."""
    if tipo == "DATA":
        data = date.fromisoformat(bruto)
        if data < MENOR_DATA:
            raise ForaDoLimite(f"a data precisa ser de {MENOR_DATA.year} em diante.")
        return data
    numero = int(bruto)
    if numero < 0:
        raise ForaDoLimite("o número não pode ser menor que zero.")
    if numero > MAIOR_INTEIRO:
        raise ForaDoLimite("o número é grande demais.")
    return numero


def limites(tipo):
    """Os mesmos limites, como o campo da página os escreve (`min` e `max`)."""
    if tipo == "DATA":
        return {"minimo": MENOR_DATA.isoformat(), "maximo": MAIOR_DATA.isoformat()}
    return {"minimo": "0", "maximo": str(MAIOR_INTEIRO)}
