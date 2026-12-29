"""A idade numa data, e quem ainda não fez 18 anos — uma conta para todos os que perguntam.

A renúncia (`208`) a escreveu primeiro; o Requerimento de Matrícula (`242`) pergunta a mesma coisa,
e duas contas de aniversário divergiriam no dia 29 de fevereiro.
"""

MAIORIDADE = 18


def idade_em(nascimento, dia):
    """Os anos completos em `dia`, ou `None` sem a data."""
    if nascimento is None:
        return None
    fez_aniversario = (dia.month, dia.day) >= (nascimento.month, nascimento.day)
    return dia.year - nascimento.year - (0 if fez_aniversario else 1)


def e_menor(nascimento, dia):
    """Menos de 18 anos em `dia`. **Sem a data, não é menor**: a falta de informação não decide."""
    idade = idade_em(nascimento, dia)
    return idade is not None and idade < MAIORIDADE


__all__ = ["MAIORIDADE", "e_menor", "idade_em"]
