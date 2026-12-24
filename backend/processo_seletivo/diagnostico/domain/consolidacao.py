"""Das situações ao veredito, e do veredito às capacidades (222, FR-12447 a FR-12452).

**É o único lugar em que essa conta é feita** (FR-12452). O comando, o endereço de monitoramento e a
página leem o que sai daqui; se um deles refizesse a regra, haveria duas respostas para a mesma
pergunta no dia em que a regra mudasse.

**A quantidade não entra** (FR-12448). A auditoria de 24/12/2026 propunha contar as verificações
por situação, e o parecer do usuário recusou: trinta verificações bem-sucedidas não tornam
aceitável uma falha crítica. A regra abaixo olha para a pior verificação de cada criticidade, e
não para quantas há.

Funções puras: recebem pares e devolvem nomes. Nada daqui toca banco, relógio ou configuração.
"""

from dataclasses import dataclass

from processo_seletivo.diagnostico.domain import nomes

SEM_EVIDENCIA = (nomes.NAO_VERIFICADO, nomes.NAO_CONFIGURADO)


@dataclass(frozen=True)
class Conclusao:
    """O veredito e os códigos das verificações que o determinaram.

    `pesam` existe para que quem mostra o resultado diga **por que** ele é o que é sem refazer a
    regra: o comando escreve "1 verificação crítica em falha", e a página da feature seguinte
    nomeia a verificação ao lado do veredito.
    """

    veredito: str
    pesam: tuple


def concluir(itens) -> Conclusao:
    """`itens` são triplas `(codigo, criticidade, situacao)`. A ordem das regras é a da FR-12447.

    "Não se aplica" não pesa em regra nenhuma: a verificação opcional com o recurso desligado não
    pode nem melhorar nem piorar o veredito.
    """
    aplicaveis = [item for item in itens if item[2] != nomes.NAO_SE_APLICA]

    criticas_em_falha = [
        codigo
        for codigo, criticidade, situacao in aplicaveis
        if criticidade == nomes.CRITICA and situacao == nomes.FALHA
    ]
    if criticas_em_falha:
        return Conclusao(nomes.COMPROMETIDO, tuple(criticas_em_falha))

    criticas_sem_evidencia = _criticas_sem_evidencia(aplicaveis)
    if criticas_sem_evidencia:
        return Conclusao(nomes.NAO_COMPROVADO, tuple(criticas_sem_evidencia))

    ressalvas = [
        codigo
        for codigo, criticidade, situacao in aplicaveis
        if situacao == nomes.ATENCAO
        or (criticidade != nomes.CRITICA and situacao in (nomes.FALHA, *SEM_EVIDENCIA))
    ]
    if ressalvas:
        return Conclusao(nomes.PRONTO_COM_RESSALVAS, tuple(ressalvas))

    return Conclusao(nomes.PRONTO, ())


def _criticas_sem_evidencia(aplicaveis) -> list:
    return [
        codigo
        for codigo, criticidade, situacao in aplicaveis
        if criticidade == nomes.CRITICA and situacao in SEM_EVIDENCIA
    ]


def encobertas(itens) -> tuple:
    """As críticas sem evidência que um veredito "comprometido" deixa de nomear (223, FR-12512).

    Com uma crítica em falha, o veredito é "comprometido" e `pesam` traz só as falhas: é o que o
    determina. Mas quem corrige a falha precisa saber o que vem depois dela — o ambiente passaria a
    "não comprovado" por estas. A página as nomeia **depois** das falhas, e pede a lista aqui, com
    o mesmo predicado da regra, para não refazer a conta na tela (FR-12452).

    Fora de "comprometido" devolve vazio: em "não comprovado" elas já são o `pesam`.
    """
    conclusao = concluir(itens)
    if conclusao.veredito != nomes.COMPROMETIDO:
        return ()
    aplicaveis = [item for item in itens if item[2] != nomes.NAO_SE_APLICA]
    return tuple(_criticas_sem_evidencia(aplicaveis))


def capacidades(itens, dependencias) -> list:
    """A situação de cada capacidade, derivada só das verificações de que ela depende (FR-12450).

    `dependencias` é a lista `(codigo_da_capacidade, codigos_das_verificacoes)`, na ordem em que as
    capacidades são apresentadas. Uma verificação de que a capacidade depende e que **não está**
    entre os itens — a completa numa execução contínua — simplesmente não entra: o veredito de uma
    execução considera o conjunto executado (FR-12415).
    """
    por_codigo = {item[0]: item for item in itens}
    resultado = []
    for capacidade, verificacoes in dependencias:
        conclusao = concluir(
            [por_codigo[codigo] for codigo in verificacoes if codigo in por_codigo]
        )
        resultado.append(
            {
                "codigo": capacidade,
                "situacao": nomes.DO_VEREDITO_A_CAPACIDADE[conclusao.veredito],
                "pesam": list(conclusao.pesam),
            }
        )
    return resultado
