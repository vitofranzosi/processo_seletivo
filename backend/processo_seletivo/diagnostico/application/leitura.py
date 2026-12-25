"""A leitura do que já foi verificado, com a validade aplicada (222, FR-12455, D-007).

Lê-se a última execução contínua e a última completa. Para cada verificação vale o resultado mais
recente; o que venceu vira "não verificado", com a data do último resultado, e o veredito é refeito
pela mesma função da gravação. **É a única vez em que a consolidação roda fora da execução, e é o
mesmo código** (FR-12452).

O endereço de monitoramento usa só a contínua (FR-12461): ele responde como está o que o servidor
verifica sozinho, e não o que alguém pediu uma vez.
"""

from datetime import datetime

from django.utils import timezone

from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.application import executar
from processo_seletivo.diagnostico.domain import nomes, tolerancias


def ultima(conjunto):
    from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico

    return ExecucaoDoDiagnostico.objects.filter(conjunto=conjunto).order_by("-iniciada_em").first()


NUNCA_EXECUTADA = (
    "Ainda não foi executada neste ambiente: esta verificação só roda na verificação completa."
)


def _vencido(resultado, agora):
    return bool(resultado["vale_ate"]) and datetime.fromisoformat(resultado["vale_ate"]) < agora


def _nunca_executada(verificacao):
    """A verificação do catálogo sem resultado em execução nenhuma (224, FR-12618).

    Só acontece antes da primeira verificação completa: a contínua não roda as três verificações
    pesadas. **Ausente, ela não pesava no veredito** — e a leitura dizia "pronto" de um ambiente
    em que a integridade dos documentos guardados, que é crítica, nunca tinha sido conferida.
    Entra como "não verificado", sem instante, e a consolidação decide o resto.
    """
    return {
        **executar._resultado(
            verificacao,
            nomes.NAO_VERIFICADO,
            NUNCA_EXECUTADA,
            verificado_em=timezone.now(),
            duracao_ms=0,
        ),
        "verificado_em": None,
        "vale_ate": None,
    }


def _com_a_validade(resultado, agora):
    if resultado["situacao"] == nomes.NAO_SE_APLICA or not _vencido(resultado, agora):
        return resultado
    quando = timezone.localtime(datetime.fromisoformat(resultado["verificado_em"]))
    return {
        **resultado,
        "situacao": nomes.NAO_VERIFICADO,
        "evidencia": (
            f"O último resultado é de {quando:%d/%m/%Y às %H:%M} e venceu: "
            f"era “{nomes.ROTULO_DA_SITUACAO[resultado['situacao']]}”."
        ),
    }


def consolidada(*, agora=None):
    """O estado conhecido do ambiente agora, ou `None` se nada foi executado ainda."""
    agora = agora or timezone.now()
    continua, completa = ultima(nomes.CONTINUA), ultima(nomes.COMPLETA)
    execucoes = [e for e in (continua, completa) if e is not None]
    if not execucoes:
        return None
    mais_recente = {}
    for execucao in sorted(execucoes, key=lambda e: e.iniciada_em):
        for resultado in execucao.resultados:
            mais_recente[resultado["codigo"]] = resultado
    # Na ordem do catálogo, e só o que o catálogo ainda conhece: um registro antigo pode citar uma
    # verificação que deixou de existir. A que o catálogo tem e nenhuma execução rodou entra como
    # "não verificado": a leitura traz sempre o catálogo inteiro.
    resultados = [
        _com_a_validade(mais_recente[v.codigo], agora)
        if v.codigo in mais_recente
        else _nunca_executada(v)
        for v in catalogo.VERIFICACOES
    ]
    conclusao, capacidades = executar.consolidar(resultados)
    referencia = max(execucoes, key=lambda e: e.iniciada_em)
    return {
        "esquema": 1,
        "ambiente": referencia.ambiente,
        "versao": {"commit": referencia.versao} if referencia.versao else None,
        "execucoes": {
            nomes.CONTINUA: _da_execucao(continua),
            nomes.COMPLETA: _da_execucao(completa),
        },
        "veredito": conclusao.veredito,
        "pesam": list(conclusao.pesam),
        "capacidades": capacidades,
        "verificacoes": resultados,
    }


def _da_execucao(execucao):
    if execucao is None:
        return None
    return {
        "id": str(execucao.id),
        "origem": execucao.origem,
        "iniciada_em": execucao.iniciada_em.isoformat(),
        "duracao_ms": execucao.duracao_ms,
        "veredito": execucao.veredito,
    }


def para_o_monitoramento(*, agora=None):
    """`(veredito, idade em segundos)` da última contínua; vencida, "não comprovado" (FR-12462)."""
    agora = agora or timezone.now()
    execucao = ultima(nomes.CONTINUA)
    if execucao is None:
        return nomes.NAO_COMPROVADO, None
    idade = agora - execucao.iniciada_em
    if idade > tolerancias.VALIDADE_CONTINUA:
        return nomes.NAO_COMPROVADO, int(idade.total_seconds())
    return execucao.veredito, max(int(idade.total_seconds()), 0)
