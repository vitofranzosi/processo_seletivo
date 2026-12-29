"""O requerimento assinado pelo responsável: o que ele é para cada pessoa (242).

**Exigir é do Edital; entregar é da forma de atender** (D-004). O Edital exige publicando um
Documento Exigido com a finalidade própria, e a ausência dele é a dispensa. A forma de atender
(`217`) só diz por onde a assinatura chega.

**A condição deste documento, o GPS responde.** Nos demais (`131`), o Edital publica o caso e a
comissão diz se a pessoa está nele. Aqui o caso é a idade no dia do envio, e quem a sabe é o
Requerimento: perguntar à comissão seria pedir que ela refizesse a conta.

**Nada se grava.** O papel se lê do Requerimento enviado, e muda com ele: quem fez 18 anos e enviou
de novo deixa de dever a assinatura (EC-1).

Funções puras.
"""

from processo_seletivo.requerimentos.domain import menoridade

#: O responsável assina; a prova da emancipação ocupa o lugar dela; a pessoa não deve nada.
DO_RESPONSAVEL = "DO_RESPONSAVEL"
DA_EMANCIPACAO = "DA_EMANCIPACAO"
DISPENSADO = "DISPENSADO"
#: Os dois em que o documento é devido.
DEVIDOS = (DO_RESPONSAVEL, DA_EMANCIPACAO)

NOME_DA_PROVA = "Prova da emancipação"
PROVAS = (
    "escritura pública ou sentença, certidão de casamento, posse em emprego público efetivo, "
    "diploma de curso superior, ou comprovante de emprego ou negócio que garanta seu sustento"
)

SEM_REQUERIMENTO = "guardian_signature_without_request"
SO_A_ASSINATURA = "only_the_signature_is_recorded_here"


def papel(requerimento, *, nascimento, hoje):
    """O que o documento é para a pessoa, ou `None` quando ainda não há como saber.

    `requerimento` é o **enviado** que vale, ou `None`. Sem ele, responde a data do cadastro: é o
    que deixa a pessoa saber antes de começar (FR-14480).
    """
    if requerimento is not None:
        if not requerimento.menor_no_envio:
            return DISPENSADO
        return DA_EMANCIPACAO if requerimento.emancipado else DO_RESPONSAVEL
    if nascimento is None:
        return None
    idade = menoridade.idade_considerada(hoje, nascimento)
    return DO_RESPONSAVEL if menoridade.e_menor(idade) else DISPENSADO


def que_valem(linhas, requerimento, *, instante):
    """As apresentações, ou as conferências, feitas **depois** do Requerimento que vale (EC-4).

    A assinatura de uma versão superada não assina a nova. `instante` é o nome do atributo de tempo.
    """
    if requerimento is None:
        return []
    return [linha for linha in linhas if getattr(linha, instante) >= requerimento.enviado_em]


__all__ = [
    "DA_EMANCIPACAO",
    "DEVIDOS",
    "DISPENSADO",
    "DO_RESPONSAVEL",
    "NOME_DA_PROVA",
    "PROVAS",
    "SEM_REQUERIMENTO",
    "SO_A_ASSINATURA",
    "papel",
    "que_valem",
]
