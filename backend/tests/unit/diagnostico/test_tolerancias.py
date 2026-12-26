"""Cada linha de "Tolerâncias e limites", no limite exato e um passo além (222, D-003).

O limite é sempre do lado tolerante: exatamente 15 minutos ainda é atenção, e a falha começa
**depois**. Um teste por tabela da spec; quem mudar um número aqui muda a tabela lá.
"""

from datetime import timedelta

import pytest

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.domain import tolerancias as t

OK, AT, FA, NV = nomes.OPERACIONAL, nomes.ATENCAO, nomes.FALHA, nomes.NAO_VERIFICADO
UM = timedelta(seconds=1)


@pytest.mark.parametrize(
    ("rotina", "atencao", "falha"),
    [
        (nomes.ROTINA_DESPACHO, timedelta(minutes=5), timedelta(minutes=15)),
        (t.ROTINA_VERIFICACAO_CONTINUA, timedelta(minutes=15), timedelta(minutes=30)),
        (nomes.ROTINA_EVENTOS, timedelta(minutes=15), timedelta(hours=2)),
        (nomes.ROTINA_LIMPEZA, timedelta(hours=26), timedelta(hours=74)),
        (nomes.ROTINA_CEP, timedelta(days=35), timedelta(days=65)),
    ],
)
def test_cada_rotina_tem_a_tolerancia_da_tabela(rotina, atencao, falha):
    """FR-12437."""
    tolerancia = t.DAS_ROTINAS[rotina]
    assert (tolerancia.atencao, tolerancia.falha) == (atencao, falha)

    def situacao(idade, desfecho=nomes.SUCESSO):
        return t.da_rotina(
            idade_do_ultimo_sucesso=idade, ultimo_desfecho=desfecho, tolerancia=tolerancia
        )

    assert situacao(timedelta(0)) == OK
    assert situacao(atencao) == OK
    assert situacao(atencao + UM) == AT
    assert situacao(falha) == AT
    assert situacao(falha + UM) == FA
    # A execução mais recente falhou: no mínimo atenção, mesmo dentro da tolerância.
    assert situacao(timedelta(0), nomes.FALHOU) == AT
    assert situacao(falha + UM, nomes.FALHOU) == FA


def test_a_limpeza_parada_ha_cinco_dias_e_falha_e_ha_trinta_horas_e_atencao():
    """O caso que o parecer apontou: a regra genérica da auditoria contradizia o protótipo."""
    tolerancia = t.DAS_ROTINAS[nomes.ROTINA_LIMPEZA]
    cinco_dias = t.da_rotina(
        idade_do_ultimo_sucesso=timedelta(days=5),
        ultimo_desfecho=nomes.SUCESSO,
        tolerancia=tolerancia,
    )
    trinta_e_uma_horas = t.da_rotina(
        idade_do_ultimo_sucesso=timedelta(hours=31),
        ultimo_desfecho=nomes.SUCESSO,
        tolerancia=tolerancia,
    )
    assert (cinco_dias, trinta_e_uma_horas) == (FA, AT)


@pytest.mark.parametrize(
    ("evidencia", "atencao", "falha"),
    [
        (t.EVIDENCIA_BACKUP, timedelta(hours=26), timedelta(hours=50)),
        (t.EVIDENCIA_VERIFICACAO_EXTERNA, timedelta(minutes=15), timedelta(hours=1)),
    ],
)
def test_as_evidencias_por_idade(evidencia, atencao, falha):
    """FR-12444."""
    tolerancia = t.DAS_EVIDENCIAS[evidencia]
    assert t.por_idade(atencao, tolerancia) == OK
    assert t.por_idade(atencao + UM, tolerancia) == AT
    assert t.por_idade(falha, tolerancia) == AT
    assert t.por_idade(falha + UM, tolerancia) == FA


def test_o_ensaio_de_restauracao_velho_e_atencao_e_nunca_falha():
    tolerancia = t.DAS_EVIDENCIAS[t.EVIDENCIA_RESTAURACAO]
    assert t.por_idade(timedelta(days=180), tolerancia) == OK
    assert t.por_idade(timedelta(days=181), tolerancia) == AT
    assert t.por_idade(timedelta(days=3650), tolerancia) == AT


def test_o_certificado_se_mede_pelo_que_falta():
    assert t.do_certificado(timedelta(days=56)) == OK
    assert t.do_certificado(timedelta(days=21)) == OK
    assert t.do_certificado(timedelta(days=21) - UM) == AT
    assert t.do_certificado(timedelta(days=7)) == AT
    assert t.do_certificado(timedelta(days=7) - UM) == FA
    assert t.do_certificado(timedelta(days=-1)) == FA


GIB = t.GIB


@pytest.mark.parametrize(
    ("percentual", "livre", "pct_inodes", "inodes", "esperado"),
    [
        (62, 190 * GIB, 3, 5_000_000, OK),
        (69, 20 * GIB, 69, 200_000, OK),
        # percentual de espaço
        (70, 190 * GIB, 3, 5_000_000, AT),
        (85, 190 * GIB, 3, 5_000_000, FA),
        # quantidade livre: um volume pequeno e pouco ocupado ainda pode estar no fim
        (40, 20 * GIB - 1, 3, 5_000_000, AT),
        (40, 5 * GIB - 1, 3, 5_000_000, FA),
        # inodes, por percentual e por quantidade
        (40, 190 * GIB, 70, 5_000_000, AT),
        (40, 190 * GIB, 85, 5_000_000, FA),
        (40, 190 * GIB, 3, 199_999, AT),
        (40, 190 * GIB, 3, 49_999, FA),
        # o pior manda
        (72, 190 * GIB, 90, 5_000_000, FA),
    ],
)
def test_o_volume_vale_pelo_pior_dos_quatro_limites(
    percentual, livre, pct_inodes, inodes, esperado
):
    """FR-12422."""
    assert (
        t.do_volume(
            percentual=percentual,
            livre=livre,
            percentual_de_inodes=pct_inodes,
            inodes_livres=inodes,
        )
        == esperado
    )


def test_o_volume_sem_informacao_de_inodes_nao_e_esgotado():
    assert t.do_volume(percentual=10, livre=100 * GIB) == OK


@pytest.mark.parametrize(
    ("pedidos", "aceitos", "nao_enviados", "esperado"),
    [
        (0, 0, 0, NV),
        (42, 42, 0, OK),
        (1, 1, 0, OK),
        (42, 41, 1, AT),
        (4, 1, 3, AT),  # menos de cinco pedidos: a maioria falhando ainda é atenção
        (5, 2, 3, FA),
        (10, 5, 5, AT),  # exatamente a metade não é "mais da metade"
        (10, 4, 6, FA),
        (3, 0, 3, FA),  # nenhum aceito é falha com qualquer quantidade
        (1, 0, 1, FA),
    ],
)
def test_a_entrada_dos_candidatos_segue_a_tabela(pedidos, aceitos, nao_enviados, esperado):
    """FR-12428."""
    assert t.da_entrada(pedidos=pedidos, aceitos=aceitos, nao_enviados=nao_enviados) == esperado


def test_os_tetos_da_amostra_e_os_limites_de_execucao_sao_os_da_spec():
    assert t.AMOSTRA_DOCUMENTOS == 200
    assert t.AMOSTRA_BYTES == 256 * 2**20
    assert t.AMOSTRA_TEMPO == timedelta(seconds=10)
    assert t.AMOSTRA_REAPROVEITAMENTO == timedelta(hours=1)
    assert t.TEMPO_POR_VERIFICACAO == timedelta(seconds=5)
    assert t.TEMPO_DA_EXECUCAO == timedelta(seconds=30)
