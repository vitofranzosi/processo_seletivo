"""O registro de execução das rotinas agendadas (222, FR-12434, FR-12435, D-002).

**É o único módulo desta app que outra app importa**, e só a partir de `management/commands/`: um
comando de rotina é ponta de entrada, como uma view — não é ato do certame, e nada o importa.
`tests/test_diagnostico_e_ponta.py` admite esse import e mais nenhum.

**Gravar o registro nunca muda o desfecho da rotina** (FR-12435). O despacho que enviou os avisos e
não conseguiu dizer que rodou enviou os avisos: a falha daqui vai ao log, e mais nada.
"""

import logging
from datetime import timedelta

from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.domain.erro import sem_mensagem

logger = logging.getLogger("processo_seletivo.diagnostico")

RESUMO_MAXIMO = 200
RETENCAO_DOS_DIAGNOSTICOS = timedelta(days=90)
# As duas mais recentes de cada conjunto ficam, com qualquer idade: são o estado conhecido.
PRESERVADAS_POR_CONJUNTO = 2


def registrar(rotina, *, iniciada_em, sucesso, resumo=""):
    """Grava que a rotina rodou — com trabalho, sem trabalho ou com falha. Nunca levanta."""
    try:
        if rotina not in nomes.ROTINAS:
            raise ValueError(f"rotina desconhecida: {rotina}")
        from processo_seletivo.diagnostico.models import ExecucaoDeRotina

        agora = timezone.now()
        desfecho = nomes.SUCESSO if sucesso else nomes.FALHOU
        # Uma transação própria, fora da do trabalho: se a rotina terminou dentro de uma transação
        # quebrada, o registro não herda o defeito dela. E uma instrução só, de inserir ou
        # atualizar: duas execuções simultâneas da mesma rotina não disputam a linha.
        with transaction.atomic():
            with connection.cursor() as cursor:
                tabela = connection.ops.quote_name(ExecucaoDeRotina._meta.db_table)
                cursor.execute(
                    f"""
                    INSERT INTO {tabela}
                        (rotina, iniciada_em, concluida_em, desfecho, resumo, ultimo_sucesso_em,
                         registrada_desde)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (rotina) DO UPDATE SET
                        iniciada_em = EXCLUDED.iniciada_em,
                        concluida_em = EXCLUDED.concluida_em,
                        desfecho = EXCLUDED.desfecho,
                        resumo = EXCLUDED.resumo,
                        ultimo_sucesso_em = COALESCE(
                            EXCLUDED.ultimo_sucesso_em, {tabela}.ultimo_sucesso_em)
                    """,  # noqa: S608 — só o nome da tabela é interpolado, e vem do modelo
                    [
                        rotina,
                        iniciada_em,
                        agora,
                        desfecho,
                        str(resumo)[:RESUMO_MAXIMO],
                        agora if sucesso else None,
                        agora,
                    ],
                )
    except Exception as erro:  # noqa: BLE001 — FR-12435: o registro não pode derrubar a rotina
        logger.error(
            "O registro de execução da rotina não foi gravado: %s.",
            sem_mensagem(erro),
            extra={"code": "diagnostico_registro_de_rotina_falhou", "operation": str(rotina)},
        )


def apagar_diagnosticos_antigos() -> int:
    """Apaga as execuções do diagnóstico com mais de 90 dias, e devolve quantas (FR-12454).

    Mora aqui, e não no comando de limpeza, porque este é o módulo que os comandos podem importar:
    o comando pede a limpeza, e quem conhece a tabela é a app dona dela.

    **É registro operacional com prazo declarado**, e não dado do certame: a regra "nada é
    excluído" é sobre o dado normativo.
    """
    from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico

    preservadas = []
    for conjunto in nomes.CONJUNTOS:
        preservadas += list(
            ExecucaoDoDiagnostico.objects.filter(conjunto=conjunto)
            .order_by("-iniciada_em")
            .values_list("id", flat=True)[:PRESERVADAS_POR_CONJUNTO]
        )
    removidas, _ = (
        ExecucaoDoDiagnostico.objects.filter(
            iniciada_em__lt=timezone.now() - RETENCAO_DOS_DIAGNOSTICOS
        )
        .exclude(id__in=preservadas)
        .delete()
    )
    return removidas


def apagar_mensagens_de_teste_antigas() -> int:
    """Apaga as mensagens de teste com mais de 90 dias, e devolve quantas (223, FR-12560).

    Mora aqui pela mesma razão da função acima, e **não** em `application/mensagem_de_teste.py`:
    aquele é o módulo que envia, e um comando de rotina não tem por que carregá-lo.

    **A trilha de auditoria não é tocada**: o evento de cada mensagem e de cada recebimento fica.
    """
    from processo_seletivo.diagnostico.domain import limites
    from processo_seletivo.diagnostico.models import MensagemDeTeste

    removidas, _ = MensagemDeTeste.objects.filter(
        pedida_em__lt=timezone.now() - limites.RETENCAO_DAS_MENSAGENS
    ).delete()
    return removidas
