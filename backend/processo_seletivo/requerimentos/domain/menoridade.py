"""Quem tem menos de 18 anos no dia do envio, e o que isso pede (242, FR-14450 a FR-14452).

**A idade é a do dia do envio**, e fica gravada nele (`menor_no_envio`): recalculá-la a cada leitura
faria o requerimento de quem era menor em março parecer de maior em dezembro, e a assinatura que se
exigiu deixaria de ter razão de ser.

**Entre duas datas, vale a que indica menoridade** (EC-3): a do Requerimento é corrigível, a do
cadastro também foi declarada, e trocar uma delas não pode ser o jeito de dispensar o responsável.

**A emancipação se declara e não libera nada sozinha** (FR-14471): aqui ela só troca o que se pede.

Funções puras: as datas e o dia chegam de quem chama.
"""

from processo_seletivo.shared.idade import MAIORIDADE, idade_em

#: Antes disso ninguém é emancipado pelas portas comuns: o ato dos pais, a economia própria e o
#: casamento pedem 16 anos (Código Civil, arts. 5º, parágrafo único, e 1.517).
IDADE_DA_EMANCIPACAO = 16

MAE, PAI, TUTOR, GUARDIAO = "MAE", "PAI", "TUTOR", "GUARDIAO"
VINCULOS = (MAE, PAI, TUTOR, GUARDIAO)

#: Os quatro que se pedem do menor, com o nome que a recusa usa.
DO_RESPONSAVEL = (
    ("responsavel_nome", "o nome do responsável legal"),
    ("responsavel_cpf", "o CPF do responsável legal"),
    ("responsavel_vinculo", "o vínculo do responsável com você"),
    ("responsavel_telefone", "o telefone do responsável legal"),
)

EMANCIPACAO_RECUSADA = "emancipation_not_admitted"
RESPONSAVEL_E_A_PROPRIA_PESSOA = "guardian_is_the_applicant"


def idade_considerada(dia, *nascimentos):
    """A menor idade entre as datas conhecidas, ou `None` sem nenhuma."""
    idades = [idade_em(nascimento, dia) for nascimento in nascimentos if nascimento is not None]
    return min(idades) if idades else None


def e_menor(idade):
    return idade is not None and idade < MAIORIDADE


def pode_ser_emancipado(idade):
    return idade is not None and IDADE_DA_EMANCIPACAO <= idade < MAIORIDADE


__all__ = [
    "DO_RESPONSAVEL",
    "EMANCIPACAO_RECUSADA",
    "GUARDIAO",
    "IDADE_DA_EMANCIPACAO",
    "MAE",
    "PAI",
    "RESPONSAVEL_E_A_PROPRIA_PESSOA",
    "TUTOR",
    "VINCULOS",
    "e_menor",
    "idade_considerada",
    "pode_ser_emancipado",
]
