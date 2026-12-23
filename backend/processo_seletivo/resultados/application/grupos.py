"""O grupo de prioridade com que cada inscrição concorre: o comprovado, ou o declarado (204, T-002).

**Aqui, e não na inscrição.** O que a pessoa declarou é imutável depois do envio, e o que a
documentação comprova é decisão de uma Etapa: mora no Resultado dela. Quem precisa do grupo que vale
— a ordem, a tela da pessoa, a publicação — pergunta a esta função, e não escolhe entre os dois.
"""

from processo_seletivo.editais.domain import grupos
from processo_seletivo.resultados.models import ResultadoEtapa


def grupos_efetivos(conteudo, inscricoes) -> dict[str, str | None]:
    """`{id da inscrição: id do grupo}` para as inscrições dadas, em uma consulta no máximo.

    `inscricoes` são dicionários com `id` e `grupo_id`. Sem Etapa da comprovação não há o que
    consultar. O Resultado que não registrou grupo — nulo — diz que o declarado se confirmou.
    """
    efetivos = {
        str(item["id"]): str(item["grupo_id"]) if item["grupo_id"] else None for item in inscricoes
    }
    etapa = grupos.etapa_da_comprovacao(conteudo)
    if etapa is None or not efetivos:
        return efetivos
    comprovados = ResultadoEtapa.vigentes.filter(
        etapa_id=etapa["id"],
        inscricao_id__in=list(efetivos),
        grupo_comprovado_id__isnull=False,
    ).values_list("inscricao_id", "grupo_comprovado_id")
    efetivos.update({str(inscricao): str(grupo) for inscricao, grupo in comprovados})
    return efetivos
