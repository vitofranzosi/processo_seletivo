"""Os e-mails que vão no evento da inscrição (FR-11409).

**O principal da conta primeiro, depois o da inscrição, depois os demais confirmados**: minúsculas,
sem repetição, até dez. Muitos leads do ifes-ads não têm CPF, e o e-mail é a outra chave; quanto
mais endereços da mesma pessoa, maior a chance de encontrar o lead, e nenhum deles é dado novo para
o Ifes.

Função pura: recebe os endereços já lidos, e não sabe de onde vieram.
"""

MAXIMO = 10


def lista(*, principal, da_inscricao, demais):
    vistos = []
    for endereco in (principal, da_inscricao, *demais):
        normalizado = (endereco or "").strip().lower()
        if normalizado and normalizado not in vistos:
            vistos.append(normalizado)
    return vistos[:MAXIMO]


__all__ = ["MAXIMO", "lista"]
